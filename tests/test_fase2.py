"""Regressões da Fase 2: atalho global (J03), captura de frase longa (J05) e gravação do settings.json (J07)."""
import faulthandler
import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import numpy as np

from app.core import config as config_module
from app.core import logging_setup
from app.core.logging_setup import Private
from app.core.config import Config, TTSConfig, VoiceConfig
from app.services.hotkey_service import HotkeyService, NullBackend
from app.services.voice_service import VoiceEvent as E, VoiceService, VoiceState as S
from tests.test_voice import CFG, SR, FakeAudio, FakeSTT, Harness, silence, speech


class RecordingSTT(FakeSTT):
    def __init__(self, texts=()):
        super().__init__(texts)
        self.seconds = []

    def transcribe(self, audio, fast=False):
        self.seconds.append(len(audio) / SR)
        return super().transcribe(audio, fast)


class TestHotkeyStartsListening(unittest.TestCase):
    """J03: `current_state` é uma propriedade; chamá-la gerava TypeError engolido e o atalho nunca ouvia."""

    def build(self, **kw):
        from PySide6.QtWidgets import QApplication
        from app.ui.hotkey_bridge import HotkeyBridge
        from app.ui.main_window import MainWindow
        self.app = QApplication.instance() or QApplication([])
        window = MainWindow(Config(data_dir=Path(tempfile.mkdtemp())))
        voice = VoiceService(CFG, audio=FakeAudio(), stt=FakeSTT())
        self.addCleanup(voice.shutdown)
        voice.start()
        self.wait(lambda: voice.current_state is S.WAITING_WAKEWORD)
        bridge = HotkeyBridge(window, HotkeyService(NullBackend("teste"), lambda: None), voice, **kw)
        return bridge, voice

    def wait(self, pred, timeout=8.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end and not pred():
            time.sleep(0.01)
        self.assertTrue(pred())

    def test_trigger_starts_listening_without_errors(self):
        bridge, voice = self.build()
        with self.assertNoLogs("jarvis.hotkey", level="ERROR"):
            bridge.trigger()
        self.wait(lambda: voice.current_state is S.LISTENING_COMMAND)

    def test_second_trigger_does_not_cancel_the_listening(self):
        bridge, voice = self.build()
        bridge.trigger()
        self.wait(lambda: voice.current_state is S.LISTENING_COMMAND)
        bridge.trigger()
        time.sleep(0.5)
        self.assertIs(voice.current_state, S.LISTENING_COMMAND)

    def test_trigger_respects_ai_in_progress_and_speech(self):
        for kw in ({"ai_busy": lambda: True}, {"tts": mock.Mock(is_speaking=lambda: True)}):
            bridge, voice = self.build(**kw)
            bridge.trigger()
            time.sleep(0.5)
            self.assertIs(voice.current_state, S.WAITING_WAKEWORD, kw)


class TestLongUtterance(unittest.TestCase):
    """J05: um pedido de até 12 s chega inteiro ao STT (antes era cortado em 6 s)."""

    def run_pipeline(self, signal, texts, cfg=CFG):
        h = Harness(stt=RecordingSTT(texts), audio=FakeAudio(signal), cfg=cfg).start()
        self.addCleanup(h.stop)
        h.wait(lambda: h.audio.pending() == 0, 20)
        time.sleep(0.4)
        return h

    def test_one_sentence_wake_and_command_of_twelve_seconds(self):
        sentence = "Ei Jarvis, um pedido bem comprido até o fim."
        h = self.run_pipeline(np.concatenate([silence(1), speech(12), silence(1.2)]), [sentence, sentence])
        self.assertEqual(h.texts(), ["um pedido bem comprido até o fim."])
        self.assertEqual(h.stt.calls, 2)  # um único trecho: ativação + 2ª passada
        for seconds in h.stt.seconds:
            self.assertGreaterEqual(seconds, 12.0)

    def test_command_of_twelve_seconds_after_the_wake_word(self):
        h = self.run_pipeline(np.concatenate([silence(1), speech(1.0), silence(1.2), speech(12), silence(1.2)]),
                              ["Ei Jarvis.", "comando longo"])
        self.assertEqual(h.texts(), ["comando longo"])
        self.assertGreaterEqual(h.stt.seconds[1], 12.0)

    def test_the_limit_is_configurable_and_still_bounds_the_segment(self):
        cfg = VoiceConfig(retry_s=0.1, stall_timeout_s=60.0, wake_window_s=3.0)
        h = self.run_pipeline(np.concatenate([silence(1), speech(8), silence(1.2)]), [""] * 4, cfg)
        self.assertGreaterEqual(h.stt.calls, 2)
        self.assertLessEqual(max(h.stt.seconds), cfg.wake_segment_frames * cfg.frame_ms / 1000)
        self.assertFalse(h.has(E.WAKE_WORD_DETECTED))


class TestSettingsFile(unittest.TestCase):
    """J07: sempre em pasta temporária; as configurações da instalação nunca são tocadas."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def load(self):
        return Config.load(data_dir=self.dir, env_file=self.dir / ".env")

    def saved(self):
        return json.loads((self.dir / "settings.json").read_text(encoding="utf-8"))

    def leftovers(self):
        return sorted(p.name for p in self.dir.glob("*.tmp"))

    def test_failure_while_writing_keeps_the_previous_file(self):
        c = self.load()
        c.set("mode", "LOCAL")
        c.save()
        before = (self.dir / "settings.json").read_bytes()
        c.set("mode", "OFFLINE")
        for target in ("os.fsync", "os.replace"):
            with mock.patch(target, side_effect=OSError("disco cheio")), self.assertRaises(OSError):
                c.save()
            self.assertEqual((self.dir / "settings.json").read_bytes(), before, target)
            self.assertEqual(self.leftovers(), [], target)

    def test_transient_permission_error_on_replace_is_retried(self):
        real, calls = os.replace, []

        def flaky(a, b):
            calls.append(b)
            if len(calls) == 1:
                raise PermissionError("em uso")
            real(a, b)

        c = self.load()
        c.set("mode", "LOCAL")
        with mock.patch("os.replace", flaky):
            c.save()
        self.assertEqual(self.saved()["mode"], "LOCAL")

    def test_previous_good_version_is_kept_as_backup(self):
        c = self.load()
        c.set("mode", "LOCAL")
        c.save()
        c.set("mode", "OFFLINE")
        c.save()
        backup = json.loads((self.dir / "settings.json.bak").read_text(encoding="utf-8"))
        self.assertEqual((backup["mode"], self.saved()["mode"]), ("LOCAL", "OFFLINE"))

    def test_corrupted_file_is_preserved_reported_and_backup_is_used(self):
        c = self.load()
        c.set("mode", "LOCAL")
        c.save()
        c.save()
        (self.dir / "settings.json").write_bytes(b'{"mode": "OFFL')
        with self.assertLogs("jarvis.config", level="WARNING"):
            c2 = self.load()
        self.assertEqual(c2.get("mode"), "LOCAL")
        self.assertIn("corrompido", c2.load_warning)
        kept = list(self.dir.glob("settings.corrompido-*.json"))
        self.assertEqual([p.read_bytes() for p in kept], [b'{"mode": "OFFL'])
        c2.save()
        self.assertEqual(self.saved()["mode"], "LOCAL")

    def test_corrupted_without_backup_uses_defaults_and_says_so(self):
        (self.dir / "settings.json").write_bytes(b"\xff\xfe lixo")
        with self.assertLogs("jarvis.config", level="WARNING"):
            c = self.load()
        self.assertEqual(c.get("mode"), "EQUILIBRADO")
        self.assertIn("padrões", c.load_warning)
        self.assertEqual(len(list(self.dir.glob("settings.corrompido-*.json"))), 1)

    def test_unreadable_file_is_never_overwritten(self):
        (self.dir / "settings.json").write_text('{"mode": "LOCAL"}', encoding="utf-8")
        with mock.patch.object(config_module, "_read_settings", side_effect=PermissionError("bloqueado")), \
                self.assertLogs("jarvis.config", level="ERROR"):
            c = self.load()
        self.assertTrue(c.load_warning)
        with self.assertRaises(OSError):
            c.save()
        self.assertEqual(self.saved(), {"mode": "LOCAL"})

    def test_bom_written_by_notepad_is_not_treated_as_corruption(self):
        (self.dir / "settings.json").write_bytes(b'\xef\xbb\xbf{"mode": "LOCAL"}')
        c = self.load()
        self.assertEqual((c.get("mode"), c.load_warning), ("LOCAL", ""))

    def test_concurrent_set_and_save(self):
        c, errors = self.load(), []

        def work(n):
            try:
                for i in range(25):
                    c.set(f"ui.k{n}_{i}", i)
                    c.save()
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=work, args=(n,)) for n in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(60)
        self.assertEqual(errors, [])
        self.assertEqual(sum(k.startswith("k") for k in self.saved()["ui"]), 100)
        self.assertEqual(self.leftovers(), [])

    def test_killing_the_process_mid_save_never_leaves_a_broken_file(self):
        script = ("import sys; sys.path.insert(0, sys.argv[1]); from app.core.config import Config; from pathlib import Path\n"
                  "c = Config(data_dir=Path(sys.argv[2])); c.set('ui.enchimento', 'x' * 200000); c.save(); print('pronto', flush=True)\n"
                  "while True: c.save()\n")
        for attempt in range(4):
            proc = subprocess.Popen([sys.executable, "-c", script, str(BASE), str(self.dir)], stdout=subprocess.PIPE)
            try:
                self.assertEqual(proc.stdout.readline().strip(), b"pronto")
                time.sleep(0.05 * (attempt + 1))
            finally:
                proc.kill()
                proc.wait(10)
                proc.stdout.close()
            c = self.load()  # como o app faria ao reabrir
            self.assertEqual((c.load_warning, len(c.get("ui.enchimento"))), ("", 200000))


class TestLogging(unittest.TestCase):
    """J09: arquivo de log com rotação e captura global, sem dados privados."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.root = logging.getLogger()
        saved = (list(self.root.handlers), self.root.level, sys.excepthook, threading.excepthook)

        def restore():
            faulthandler.disable()
            for h in list(self.root.handlers):
                if h not in saved[0]:
                    self.root.removeHandler(h)
                    h.close()
            self.root.setLevel(saved[1])
            sys.excepthook, threading.excepthook = saved[2], saved[3]

        self.addCleanup(restore)
        self.path = logging_setup.setup_logging(self.dir, console=False)

    def text(self):
        for h in self.root.handlers:
            h.flush()
        return self.path.read_text(encoding="utf-8")

    def test_private_content_never_reaches_the_file(self):
        voice = logging.getLogger("jarvis.voice")
        voice.info("[VOICE] Texto reconhecido: %s", Private("segredo"))
        voice.info("texto livre %s e %r", "minha senha do banco", "ligar para a Maria")
        voice.warning("[X] %s", RuntimeError("conteudo do e-mail privado"))
        voice.info("[X] %s", "sk-ant-api03-ABC")
        voice.info("[X] %s", "pessoa@exemplo.com")
        voice.info("[X] %s", "https://calendar.google.com/ical/private-abc/basic.ics")
        logging.getLogger("httpx2").warning("GET https://exemplo.com/private-token-xyz")
        text = self.text()
        for banned in ("segredo", "senha", "Maria", "conteudo", "sk-ant", "pessoa@", "private-abc", "private-token"):
            self.assertNotIn(banned, text)
        self.assertIn("Texto reconhecido: <omitido>", text)
        self.assertIn("<RuntimeError>", text)
        self.assertIn("mensagem de biblioteca omitida", text)

    def test_numbers_identifiers_and_module_are_kept(self):
        logging.getLogger("jarvis.ai").info("[AI] %s: entrada=%d %.1fs %s", "a1b2c3d4", 42, 1.25, "rate_limit")
        self.assertIn("INFO jarvis.ai [AI] a1b2c3d4: entrada=42 1.2s rate_limit", self.text())

    def test_unhandled_errors_are_recorded_with_stack_and_without_message(self):
        def boom():
            conteudo = "frase particular"
            raise ValueError(conteudo)

        try:
            boom()
        except ValueError:
            sys.excepthook(*sys.exc_info())
        thread = threading.Thread(target=boom)
        thread.start()
        thread.join(5)
        text = self.text()
        self.assertEqual(text.count("CRITICAL jarvis [APP] erro não tratado"), 2)
        self.assertEqual(text.count("em boom"), 2)
        self.assertIn("ValueError", text)
        self.assertNotIn("particular", text)

    def test_the_file_rotates_and_is_bounded(self):
        for _ in range(60000):
            logging.getLogger("jarvis").info("[APP] linha de preenchimento para a rotação do arquivo de log %d", 123456)
        files = sorted(p.name for p in self.dir.glob("jarvis.log*"))
        self.assertEqual(files, ["jarvis.log", "jarvis.log.1", "jarvis.log.2", "jarvis.log.3"])
        self.assertTrue(all((self.dir / f).stat().st_size <= logging_setup.MAX_BYTES for f in files))

    def test_unusable_log_folder_does_not_stop_the_app(self):
        blocker = self.dir / "arquivo"
        blocker.write_text("x")
        self.assertIsNone(logging_setup.setup_logging(blocker / "logs", console=False))


class TestInstallDefaults(unittest.TestCase):
    """J08: o que os scripts baixam por padrão é o que o app carrega."""

    def script(self, name):
        import importlib.util
        spec = importlib.util.spec_from_file_location(name, BASE / "scripts" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_download_defaults_match_the_app(self):
        stt, tts = self.script("download_model"), self.script("download_tts_model")
        self.assertEqual(stt.DEFAULT_SIZE, VoiceConfig().stt_model)
        files = tts.VARIANTS[tts.DEFAULT_VARIANT]
        self.assertIn(TTSConfig().model_file.name, files)
        self.assertIn(TTSConfig().voices_file.name, files)
        self.assertEqual(TTSConfig().model_file.parent, tts.DEST)


class TestContrast(unittest.TestCase):
    """J17: texto normal com pelo menos 4,5:1 (WCAG AA) sobre todos os fundos em que aparece."""

    @staticmethod
    def ratio(a, b):
        def lum(h):
            c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
            return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

        high, low = sorted((lum(a), lum(b)), reverse=True)
        return (high + 0.05) / (low + 0.05)

    def test_every_text_color_on_every_background(self):
        from app.ui.styles.theme import COLORS, STATE_COLORS
        texts = {k: COLORS[k] for k in ("text", "text_muted", "text_dim", "accent", "accent_alt")}
        texts.update({f"estado {s.name}": c for s, c in STATE_COLORS.items()})
        for name, fg in texts.items():
            for bg in ("bg", "panel", "panel_alt", "bubble_user", "bubble_jarvis"):
                self.assertGreaterEqual(self.ratio(fg, COLORS[bg]), 4.5, f"{name} sobre {bg}")

    def test_dim_text_stays_dimmer_than_muted_text(self):
        from app.ui.styles.theme import COLORS
        self.assertLess(self.ratio(COLORS["text_dim"], COLORS["panel"]), self.ratio(COLORS["text_muted"], COLORS["panel"]) - 1.5)


class TestVoiceTools(unittest.TestCase):
    """J04/J10: ferramentas de medição, com STT falso (os números reais dependem de modelos e gravações)."""

    def script(self, name):
        import importlib.util
        spec = importlib.util.spec_from_file_location(name, BASE / "scripts" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_wake_evaluation_counts_hits_and_false_positives(self):
        module = self.script("avaliar_wake")
        files = [Path("sim_1.wav"), Path("sim_2.wav"), Path("nao_1.wav"), Path("nao_2.wav")]
        clip = np.concatenate([silence(0.5), speech(1.2)])  # termina em fala: a ferramenta fecha o trecho sozinha
        stt = FakeSTT(["Ei Jarvis.", "bom dia", "Ei Jarvis.", "o jogo foi bom"])
        r = module.evaluate(files, lambda p: clip, stt, CFG)
        self.assertEqual((r["positivos"], r["ativados"], r["taxa_ativacao"], r["falsos_positivos"]), (2, 1, 0.5, 1))
        self.assertAlmostEqual(r["audio_negativo_min"], 2 * len(clip) / SR / 60, places=2)
        self.assertAlmostEqual(r["falsos_por_hora"], 3600 / (2 * len(clip) / SR), delta=1)

    def test_comparison_lists_missing_models_and_downloads_nothing(self):
        empty = tempfile.mkdtemp()
        out = subprocess.run([sys.executable, str(BASE / "scripts" / "comparar_stt.py"), "--wav-dir", empty, "--fonte", "sintetico",
                              "--models-dir", empty], capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=120)
        self.assertEqual(out.returncode, 1)
        self.assertIn("Ausentes (não comparados): base, small, medium", out.stdout)
        self.assertEqual(os.listdir(empty), [])


class TestWakeAtStartOfSentence(unittest.TestCase):
    """J10: a chamada precisa abrir a frase; falar DO Jarvis no meio dela não ativa."""

    def found(self, text, **kw):
        from app.services.wakeword_service import WakeWordService
        return WakeWordService(lambda a: "", VoiceConfig(**kw)).match(text).found

    def test_mentions_in_the_middle_of_a_sentence_do_not_activate(self):
        for text in ("Eu disse ei Jarvis ontem para testar.", "Eu disse e já vis ontem para testar.", "Ela falou oi Jarvis.", "Meu amigo ei Jarvis"):
            self.assertFalse(self.found(text), text)
            self.assertFalse(self.found(text, wake_allow_name_only=True), text)

    def test_calls_with_openers_still_activate(self):
        for text in ("Ei Jarvis.", "Ah, ei Jarvis, abra o Spotify.", "Então, oi Jarvis!", "Eijarvis", "Ei já vis, que horas são?"):
            self.assertTrue(self.found(text), text)
        self.assertTrue(self.found("Jarvis, que horas são?", wake_allow_name_only=True))


class TestChatDoesNotGrowForever(unittest.TestCase):
    """Achado na sessão longa: a tela guardava um widget por mensagem para sempre."""

    def test_old_bubbles_leave_the_screen_and_newest_stay(self):
        from PySide6.QtCore import QCoreApplication, QEvent
        from PySide6.QtWidgets import QApplication

        from app.ui.components.chat_view import ChatView, MessageBubble, MessageRole

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        chat = ChatView()
        chat.MAX_BUBBLES = 5
        for n in range(12):
            chat.add_message(MessageRole.USER, f"mensagem {n}")
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()
        self.assertEqual([b._text for b in chat._bubbles], [f"mensagem {n}" for n in range(7, 12)])
        self.assertEqual(len(chat.widget().findChildren(MessageBubble)), 5)
        chat.close()


class TestShortEncoderWindow(unittest.TestCase):
    def service(self, **kw):
        from app.services.stt_service import STTService
        return STTService(VoiceConfig(**kw))

    def test_window_never_cuts_speech(self):
        stt = self.service()
        self.assertEqual(stt.window_frames(16_000), 1500)           # 1 s de fala: janela mínima
        self.assertEqual(stt.window_frames(16_000 * 15), 1600)      # 15 s: a fala inteira mais 1 s
        self.assertEqual(stt.window_frames(16_000 * 40), 3000)      # nunca passa dos 30 s do modelo
        self.assertEqual(self.service(stt_window_s=30).window_frames(16_000), 3000)

    def test_encoder_receives_the_trimmed_features(self):
        class Model:
            def encode(self, features):
                return features.shape

        stt, model = self.service(), Model()
        stt._shorten_encoder(model)
        features = np.zeros((80, 3000), dtype=np.float32)
        self.assertEqual(model.encode(features), (80, 3000))  # sem transcrição em curso: não mexe
        stt._frames = 1500
        self.assertEqual(model.encode(features), (80, 1500))

    def test_installed_library_still_has_the_hook_point(self):
        from faster_whisper import WhisperModel

        self.assertTrue(callable(getattr(WhisperModel, "encode", None)))


class TestMisheardOpenVerb(unittest.TestCase):
    """Uso real: o STT escreveu "Abro o Spotify" e "Apera o Spotify", e o pedido caiu na IA."""

    def test_misheard_verbs_still_ask_to_open(self):
        from app.core.action_intents import classify_action

        good = classify_action("Abra o Spotify.")
        for text in ("Abro o Spotify.", "Apera o Spotify.", "Abram o Spotify."):
            self.assertEqual(classify_action(text), good, text)


if __name__ == "__main__":
    unittest.main()
