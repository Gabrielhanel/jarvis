"""Fase 3 (pacote): comandos de voz de mudo, texto ouvido na barra, indicador de estado, bandeja, ícone, pastas do executável."""
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_voice import CFG, E, S, Harness, silence, speech  # define QT_QPA_PLATFORM e o sys.path

import numpy as np
from PySide6.QtWidgets import QApplication

from app.core.config import Config
from app.core.user_settings import SETTINGS, coerce
from app.services.voice_service import VoiceService
from app.services.wakeword_service import WakeWordService
from app.ui.components import MessageRole
from app.ui.main_window import MainWindow
from app.ui.states import JarvisState
from app.ui.voice_bridge import VoiceBridge

ROOT = Path(__file__).resolve().parents[1]
app = QApplication.instance() or QApplication([])


class TestMuteByVoice(unittest.TestCase):
    wake = WakeWordService(lambda a: "", CFG)

    def test_accepts_silence_and_mute_after_the_name(self):
        for text in ("Jarvis, silêncio.", "Ei Jarvis, mudo!", "jarvis mudo", "Ok Jarvis, silencio"):
            self.assertTrue(self.wake.is_mute(text), text)

    def test_ignores_lookalikes(self):
        for text in ("O mundo está em silêncio", "Davi, mudo", "Faça silêncio, Jarvis", "O Jarvis ficou mudo", "mudo", "Jarvis, o mundo é grande"):
            self.assertFalse(self.wake.is_mute(text), text)

    def test_mute_and_stop_are_different_commands(self):
        self.assertFalse(self.wake.is_stop("Jarvis, mudo"))
        self.assertFalse(self.wake.is_mute("Jarvis, pare"))

    def utterance(self):
        return np.concatenate([silence(0.6), speech(1.0), silence(1.2)])

    def test_heard_while_speaking_emits_mute_request(self):
        h = Harness(texts=["Jarvis, silêncio."]).start()
        self.addCleanup(h.stop)
        self.assertTrue(h.wait(lambda: h.pipeline.state is S.WAITING_WAKEWORD))
        h.pipeline.suspend()
        h.wait(lambda: h.pipeline._paused)
        h.audio.feed(self.utterance())
        h.settle()
        self.assertEqual((h.count(E.MUTE_REQUESTED), h.count(E.STOP_REQUESTED), h.texts()), (1, 0, []))

    def test_heard_while_idle_is_not_sent_to_the_assistant_and_is_shown(self):
        h = Harness(self.utterance(), texts=["Jarvis, mudo."]).start()
        self.addCleanup(h.stop)
        h.settle()
        self.assertEqual((h.count(E.MUTE_REQUESTED), h.count(E.WAKE_WORD_DETECTED), h.texts()), (1, 0, []))
        self.assertEqual([a for e, a in h.events if e == E.HEARD], [("Jarvis, mudo.", False)])

    def test_ordinary_speech_is_reported_as_heard_without_waking(self):
        h = Harness(self.utterance(), texts=["hoje o dia está bonito"]).start()
        self.addCleanup(h.stop)
        h.settle()
        self.assertEqual(([a for e, a in h.events if e == E.HEARD], h.count(E.WAKE_WORD_DETECTED)), ([("hoje o dia está bonito", False)], 0))

    def test_service_mutes_the_microphone_when_the_request_arrives(self):
        voice, seen = VoiceService(CFG), []
        voice.muted_changed.connect(seen.append)
        voice._dispatch(E.MUTE_REQUESTED)
        self.assertEqual((voice.muted, seen), (True, [True]))


class TestSilentMicrophone(unittest.TestCase):
    def test_zeros_for_six_seconds_raise_one_warning_and_real_sound_clears_it(self):
        h = Harness(np.zeros(int(16000 * 7.5), np.int16)).start()
        self.addCleanup(h.stop)
        self.assertTrue(h.wait(lambda: h.count(E.MICROPHONE_SILENT) >= 1, 15))
        h.wait(lambda: False, 0.5)
        self.assertEqual(h.count(E.MICROPHONE_SILENT), 1)  # avisa uma vez, não a cada quadro
        h.audio.feed(np.concatenate([silence(0.5), speech(1.0)]))
        h.settle()
        self.assertFalse(h.pipeline._silent_told)

    def test_normal_room_noise_is_not_silence(self):
        h = Harness(silence(7.0)).start()
        self.addCleanup(h.stop)
        h.settle()
        self.assertEqual(h.count(E.MICROPHONE_SILENT), 0)


class TestHeardAndPill(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.w = MainWindow(Config(data_dir=Path(self._dir.name)))
        self.addCleanup(self.w.close)

    def test_bridge_shows_what_was_heard_and_understood(self):
        voice = VoiceService(CFG)
        VoiceBridge(self.w, voice)
        voice.heard.emit("bom dia", False)
        app.processEvents()
        self.assertEqual(self.w.status_bar._heard.text(), "Ouvi: “bom dia” · sem “Ei Jarvis”")
        voice.heard.emit("Ei Jarvis, oi", True)
        app.processEvents()
        self.assertEqual(self.w.status_bar._heard.text(), "Ouvi: “Ei Jarvis, oi”")
        voice.text_recognized.emit("que horas são", "id1")
        app.processEvents()
        self.assertEqual(self.w.status_bar._heard.text(), "Entendi: “que horas são”")

    def test_long_text_is_cut_to_fit(self):
        self.w.status_bar.set_heard("palavra " * 80)
        self.assertTrue(self.w.status_bar._heard.text().endswith("…"))

    def test_pill_follows_state_and_mute(self):
        w = self.w
        self.assertIn("Pronto", w.state_pill.text())
        for state in (JarvisState.LISTENING, JarvisState.THINKING, JarvisState.SPEAKING, JarvisState.ERROR):
            w.set_state(state)
            self.assertIn(state.label, w.state_pill.text())
        self.assertTrue(w._pulse.isActive() is False)  # erro não pisca
        w.set_state(JarvisState.LISTENING)
        self.assertTrue(w._pulse.isActive())
        w.set_state(JarvisState.IDLE)
        w.set_mic_muted(True)
        self.assertIn("mudo", w.state_pill.text())
        self.assertFalse(w._pulse.isActive())
        w.set_mic_muted(False)
        self.assertIn("Pronto", w.state_pill.text())


class TestTray(unittest.TestCase):
    def setUp(self):
        from app.ui.icon import app_icon
        from app.ui.tray import TrayController
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.w = MainWindow(Config(data_dir=Path(self._dir.name)))
        self.w.show()
        self.voice = VoiceService(CFG)
        self.tray = TrayController(self.w, app_icon(), self.voice)
        self.addCleanup(self.w.close)

    def test_without_a_system_tray_it_stays_off_and_closing_is_normal(self):
        if self.tray.available:
            self.skipTest("este ambiente tem bandeja")
        self.assertFalse(self.tray.apply(True, True))
        self.assertFalse(self.tray.eventFilter(self.w, _CloseEvent()))

    def test_close_only_hides_when_enabled_and_tray_visible(self):
        self.tray.tray.isVisible = lambda: True
        self.tray._close_to_tray = True
        ev = _CloseEvent()
        self.assertTrue(self.tray.eventFilter(self.w, ev))
        self.assertTrue(ev.ignored and not self.w.isVisible())
        self.tray._close_to_tray = False
        ev2 = _CloseEvent()
        self.assertFalse(self.tray.eventFilter(self.w, ev2))
        self.assertFalse(ev2.ignored)

    def test_menu_stays_in_sync_with_focus_and_mute(self):
        self.w.set_focus_mode(True)
        self.assertTrue(self.tray.focus_action.isChecked())
        self.voice.set_muted(True)
        self.assertTrue(self.tray.mute_action.isChecked())
        self.voice.set_muted(False)
        self.assertFalse(self.tray.mute_action.isChecked())


class _CloseEvent:
    def __init__(self): self.ignored = False
    def type(self):
        from PySide6.QtCore import QEvent
        return QEvent.Type.Close
    def ignore(self): self.ignored = True


class TestSettingsAndIcon(unittest.TestCase):
    def test_new_preferences_have_safe_defaults(self):
        self.assertEqual([SETTINGS[k].default for k in ("ui.start_in_focus", "ui.tray_icon", "ui.close_to_tray")], [False, True, False])
        self.assertIsNotNone(coerce(SETTINGS["ui.close_to_tray"], "sim")[1])

    def test_icon_has_every_size_and_the_ico_file_is_valid(self):
        from app.ui.icon import SIZES, app_icon, draw_icon
        self.assertTrue(all(draw_icon(s).width() == s for s in SIZES))
        self.assertFalse(app_icon().isNull())
        data = (ROOT / "assets" / "icon" / "jarvis.ico").read_bytes()
        reserved, kind, count = struct.unpack("<HHH", data[:6])
        self.assertEqual((reserved, kind, count), (0, 1, len(SIZES)))
        sizes = [struct.unpack("<BB", data[6 + 16 * i:8 + 16 * i])[0] or 256 for i in range(count)]
        self.assertEqual(sizes, list(SIZES))
        for i in range(count):
            length, offset = struct.unpack("<II", data[14 + 16 * i:22 + 16 * i])
            self.assertEqual(data[offset:offset + 8], b"\x89PNG\r\n\x1a\n")

    def test_installed_program_keeps_user_data_outside_the_program_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = ("import sys, json; sys.frozen = True; sys.executable = r'%s'\n"
                    "from app.core import config as c\n"
                    "print(json.dumps([str(c.DATA_DIR), str(c.ENV_FILE), str(c.MODELS_DIR)]))" % (Path(tmp) / "Programa" / "Jarvis.exe"))
            env = {**os.environ, "APPDATA": str(Path(tmp) / "Roaming"), "PYTHONDONTWRITEBYTECODE": "1"}
            out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout
            import json
            data, env_file, models = (Path(p) for p in json.loads(out.strip().splitlines()[-1]))
            self.assertEqual(data, Path(tmp) / "Roaming" / "Jarvis" / "data")
            self.assertEqual(env_file, Path(tmp) / "Roaming" / "Jarvis" / ".env")
            self.assertEqual(models, Path(tmp) / "Roaming" / "Jarvis" / "models")  # sem modelos ao lado do programa


if __name__ == "__main__":
    unittest.main()


class TestLayoutModes(unittest.TestCase):
    """Modos A (robô + gaveta do chat), E (imersivo) e D (mini flutuante)."""
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.w = MainWindow(Config(data_dir=Path(self._dir.name)))
        self.w.resize(1300, 800)
        self.w.show()
        self.addCleanup(self.w.close)
        app.processEvents()

    def vis(self, x):
        return x.isVisible()

    def test_f11_toggles_real_fullscreen_and_esc_leaves_it(self):
        w = self.w
        self.assertFalse(w.is_fullscreen)
        w.toggle_fullscreen()
        self.assertTrue(w.is_fullscreen)
        self.assertEqual(w.ui_mode, "A")  # F11 não muda o layout
        w.set_fullscreen(False)
        self.assertFalse(w.is_fullscreen)

    def test_immersive_mode_goes_fullscreen_and_leaving_it_restores(self):
        w = self.w
        w.set_ui_mode("E")
        self.assertTrue(w.is_fullscreen)
        w.set_ui_mode("A")
        self.assertFalse(w.is_fullscreen)
        w.set_ui_mode("E")
        w.set_focus_mode(False)  # sai do imersivo
        self.assertEqual((w.ui_mode, w.is_fullscreen), ("A", False))

    def test_manual_fullscreen_survives_leaving_immersive_and_mini_has_none(self):
        w = self.w
        w.toggle_fullscreen()
        w.set_ui_mode("E")
        w.set_ui_mode("A")
        self.assertTrue(w.is_fullscreen)  # foi o usuário que ligou
        w.set_ui_mode("D")
        self.assertFalse(w.is_fullscreen)

    def test_default_is_a_with_the_drawer_open_and_conversations_inside_it(self):
        w = self.w
        self.assertEqual((w.ui_mode, w.drawer_open), ("A", True))
        self.assertTrue(all(self.vis(x) for x in (w.orb, w._drawer, w.chat, w.sidebar, w.input_bar, w.header)))
        self.assertIs(w.sidebar.parentWidget(), w._drawer)  # a lista de conversas mora dentro da gaveta

    def test_drawer_opens_and_closes_without_losing_messages(self):
        w = self.w
        w.add_message(MessageRole.USER, "oi")
        w.toggle_drawer()
        self.assertFalse(self.vis(w._drawer) or self.vis(w.chat))
        self.assertTrue(self.vis(w.input_bar))  # digitar continua possível
        w.toggle_drawer()
        self.assertTrue(self.vis(w.chat))
        self.assertEqual(len(w.chat._bubbles), 1)

    def test_e_is_the_old_focus_mode(self):
        w, seen = self.w, []
        w.focus_mode_changed.connect(seen.append)
        w.set_ui_mode("E")
        self.assertEqual((w.focus_mode, seen, self.vis(w._drawer)), (True, [True], False))
        w.set_ui_mode("A")
        self.assertEqual((w.focus_mode, seen, self.vis(w._drawer)), (False, [True, False], True))

    def test_d_is_small_floating_without_frame_and_returns_to_the_same_place(self):
        from PySide6.QtCore import Qt
        w = self.w
        before = w.geometry()
        w.set_ui_mode("D")
        app.processEvents()
        flags = w.windowFlags()
        self.assertTrue(flags & Qt.WindowType.FramelessWindowHint and flags & Qt.WindowType.WindowStaysOnTopHint)
        self.assertTrue(w.width() < 500 and self.vis(w.mini) and self.vis(w.orb))
        self.assertFalse(any(self.vis(x) for x in (w.header, w._drawer, w.status_bar, w.input_bar)))
        w.mini.expand_button.click()
        app.processEvents()
        self.assertEqual((w.ui_mode, w.geometry().size()), ("A", before.size()))
        self.assertFalse(w.windowFlags() & Qt.WindowType.FramelessWindowHint)

    def test_mini_buttons_use_the_same_signals_and_follow_mute(self):
        w, got = self.w, []
        w.microphone_clicked.connect(lambda: got.append("mic"))
        w.mute_clicked.connect(lambda: got.append("mudo"))
        w.stop_speech_clicked.connect(lambda: got.append("parar"))
        w.set_ui_mode("D")
        for b in (w.mini.mic_button, w.mini.mute_button, w.mini.stop_button):
            b.click()
        self.assertEqual(got, ["mic", "mudo", "parar"])
        w.set_mic_muted(True)
        self.assertIn("MUDO", w.mini.mute_button.text())

    def test_replies_show_as_caption_in_e_and_d_and_system_notices_as_toast_in_a(self):
        w = self.w
        w.add_message(MessageRole.SYSTEM, "Sem rede agora")
        self.assertTrue(w.toast.isVisible() and "Sem rede" in w.toast.text())
        for mode in ("E", "D"):
            w.set_ui_mode(mode)
            w.add_message(MessageRole.JARVIS, f"resposta no {mode}")
            self.assertEqual(w.caption.text(), f"resposta no {mode}")
        w.set_ui_mode("A")
        self.assertFalse(w.caption.isVisible())

    def test_shortcuts_and_palette(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QKeySequence
        from PySide6.QtTest import QTest
        w, calls = self.w, []
        QTest.keyClick(w, Qt.Key.Key_2, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(w.ui_mode, "E")
        QTest.keyClick(w, Qt.Key.Key_3, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(w.ui_mode, "D")
        QTest.keyClick(w, Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(w.ui_mode, "A")
        w.settings_clicked.connect(lambda: calls.append("config"))
        w.open_palette()
        self.assertTrue(w._palette.isVisible())
        w._palette.edit.setText("CONFIGURACOES")  # sem acento e em maiúsculas também acha
        self.assertEqual(w._palette.list.count(), 1)
        w._palette.run_current()
        self.assertEqual(calls, ["config"])

    def test_every_header_button_has_a_hover_label_and_settings_use_tabs(self):
        from app.services.settings_service import SettingsService
        from app.ui.settings_dialog import SettingsDialog
        h = self.w.header
        for b in (h.chat_button, h.conversations_button, h.morning_button, h.panels_button, h.focus_button, h.mini_button, h.voice_button, h.settings_button):
            self.assertTrue(b.toolTip() and b.accessibleName(), b)
        dlg = SettingsDialog(SettingsService(Config(data_dir=Path(self._dir.name))), None)
        names = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
        self.assertGreaterEqual(len(names), 5)
        self.assertEqual(len(set(names)), len(names))
        self.assertTrue({"ui.layout", "ui.start_layout", "ui.chat_drawer"} <= set(dlg.widgets))


class TestPackagingScripts(unittest.TestCase):
    def test_version_has_a_single_source_read_by_app_spec_and_installer(self):
        from app import __version__
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(__version__, version)
        self.assertIn("VERSION", (ROOT / "packaging" / "jarvis.spec").read_text(encoding="utf-8"))
        iss = (ROOT / "packaging" / "jarvis.iss").read_text(encoding="utf-8")
        self.assertIn('FileOpen("..\\VERSION")', iss)
        self.assertNotRegex(iss, r"AppVersion=\d")

    def test_build_script_has_no_hard_coded_user_paths_and_never_downloads(self):
        text = (ROOT / "packaging" / "build.cmd").read_text(encoding="utf-8")
        for bad in ("C:\\Users", "curl", "Invoke-WebRequest", "pip install", "bitsadmin"):
            self.assertNotIn(bad, text)
        self.assertIn("JARVIS_PY", text)
        self.assertIn("JARVIS_TOOLS", text)

    def test_installer_is_pt_br_with_unchecked_startup_and_desktop_tasks(self):
        iss = (ROOT / "packaging" / "jarvis.iss").read_text(encoding="utf-8")
        self.assertIn("BrazilianPortuguese.isl", iss)
        self.assertEqual(sum("Flags: unchecked" in l for l in iss.splitlines() if l.startswith("Name:") and "Tasks" not in l or "GroupDescription" in l), 2)
        self.assertIn("Abrir o Jarvis", iss)
        self.assertIn("uninsdeletevalue", iss)

    def test_release_check_blocks_personal_files_models_and_identical_copies(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("release", ROOT / "packaging" / "release.py")
        rel = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rel)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "data").mkdir()
            (tmp / "data" / "meu.txt").write_text("conteúdo só meu", encoding="utf-8")
            prog = tmp / "dist" / "Jarvis"
            (prog / "_internal").mkdir(parents=True)
            (prog / "Jarvis.exe").write_bytes(b"exe")
            rel.ROOT, rel.PROGRAM = tmp, prog
            self.assertEqual(rel.check_package(), [])
            (prog / ".env").write_text("x", encoding="utf-8")
            (prog / "_internal" / "jarvis.db").write_bytes(b"db")
            (prog / "_internal" / "model.bin").write_bytes(b"m")
            (prog / "_internal" / "copia.dat").write_text("conteúdo só meu", encoding="utf-8")
            found = " | ".join(rel.check_package())
            for expected in (".env", "jarvis.db", "model.bin", "meu.txt"):
                self.assertIn(expected, found)

    def test_missing_model_help_points_to_the_folder_when_installed(self):
        code = ("import sys; sys.frozen = True; sys.executable = r'C:\\\\x\\\\Jarvis.exe'\n"
                "from app.core import config as c\nprint(c.missing_model_help('tts'))")
        env = {**os.environ, "APPDATA": tempfile.gettempdir(), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True, encoding="utf-8").stdout
        self.assertIn("models", out)
        self.assertNotIn("python scripts", out)
        self.assertIn("python scripts", __import__("app.core.config", fromlist=["x"]).missing_model_help("tts"))


class TestModelsSetup(unittest.TestCase):
    def make_models(self, root: Path, extra=True):
        (root / "faster-whisper-medium" / ".cache").mkdir(parents=True)
        (root / "kokoro").mkdir(parents=True)
        (root / "faster-whisper-medium" / "model.bin").write_bytes(b"m" * 100)
        (root / "faster-whisper-medium" / "config.json").write_text("{}")
        (root / "faster-whisper-medium" / ".cache" / "meta").write_text("x")
        (root / "kokoro" / "kokoro-v1.0.onnx").write_bytes(b"o" * 50)
        (root / "kokoro" / "voices-v1.0.bin").write_bytes(b"v" * 20)
        if extra:
            (root / "kokoro" / "outro.bin").write_bytes(b"z" * 999)

    def test_detection_needs_all_three_pieces(self):
        from app.core import models_setup as ms
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.assertIsNone(ms.find_models(tmp))
            self.make_models(tmp / "ok")
            self.assertIsNotNone(ms.find_models(tmp / "ok"))
            (tmp / "ok" / "kokoro" / "voices-v1.0.bin").unlink()
            self.assertIsNone(ms.find_models(tmp / "ok"))

    def test_copy_takes_only_what_is_needed_reports_progress_and_resumes(self):
        from app.core import models_setup as ms
        with tempfile.TemporaryDirectory() as tmp:
            src, dst, seen = Path(tmp) / "src", Path(tmp) / "dst", []
            self.make_models(src)
            self.assertEqual(ms.total_size(src), 100 + 2 + 50 + 20)  # sem outro.bin e sem .cache
            copied = ms.copy_models(src, dst, lambda d, t: seen.append((d, t)))
            self.assertEqual(copied, 172)
            self.assertEqual(sorted(p.relative_to(dst).as_posix() for p in dst.rglob("*") if p.is_file()),
                             ["faster-whisper-medium/config.json", "faster-whisper-medium/model.bin", "kokoro/kokoro-v1.0.onnx", "kokoro/voices-v1.0.bin"])
            self.assertEqual(seen[-1], (172, 172))
            self.assertEqual(ms.copy_models(src, dst), 0)  # repetir não copia de novo
            self.assertTrue(ms.find_models(dst))

    def test_cancel_leaves_no_half_file(self):
        from app.core import models_setup as ms
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "src", Path(tmp) / "dst"
            self.make_models(src)
            ms.copy_models(src, dst, cancelled=lambda: True)
            self.assertEqual([p for p in dst.rglob("*.parte")], [])
            self.assertFalse(ms.find_models(dst))

    def test_notice_buttons_save_paths_or_copy_and_never_download(self):
        from app.ui import models_setup as ui_ms
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            src = tmp / "origem"
            self.make_models(src, extra=False)
            cfg = Config(data_dir=tmp / "data")
            w = MainWindow(cfg)
            self.addCleanup(w.close)
            said = []
            ctl = ui_ms.ModelsSetup(w, cfg, pick_dir=lambda: str(src), say=lambda t, m: said.append(t), ask=lambda t, m: True)
            w.show_models_notice()
            self.assertTrue(w.models_notice.isVisibleTo(w))
            w.models_choose_button.click()
            self.assertEqual(cfg.get("listening.stt_model_dir"), str(src / "faster-whisper-medium"))
            self.assertEqual(cfg.get("tts.voices_path"), str(src / "kokoro" / "voices-v1.0.bin"))
            self.assertFalse(w.models_notice.isVisibleTo(w))
            ctl._pick = lambda: str(tmp)  # pasta sem modelos
            self.assertFalse(ctl.choose_folder())
            self.assertEqual(said[-1], "Pasta sem os modelos")

    def test_missing_model_errors_show_the_notice(self):
        from app.ui.speech_bridge import SpeechBridge  # noqa: F401
        with tempfile.TemporaryDirectory() as tmp:
            w = MainWindow(Config(data_dir=Path(tmp)))
            self.addCleanup(w.close)
            voice = VoiceService(CFG)
            VoiceBridge(w, voice)
            voice.stt_unavailable.emit("Modelo de reconhecimento de voz não encontrado em X")
            app.processEvents()
            self.assertTrue(w.models_notice.isVisibleTo(w))

    def test_fresh_installed_app_starts_in_local_mode(self):
        code = ("import sys; sys.frozen = True; sys.executable = r'C:\\\\x\\\\Jarvis.exe'\n"
                "from app.core.config import _defaults\nprint(_defaults()['mode'])")
        env = {**os.environ, "APPDATA": tempfile.gettempdir(), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, "LOCAL")
        from app.core.config import _defaults
        self.assertEqual(_defaults()["mode"], "EQUILIBRADO")  # rodando do código-fonte nada muda
