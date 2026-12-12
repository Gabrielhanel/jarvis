"""Modo só o robô e a contagem de mensagens da lista de conversas."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from app.core.config import Config
from app.services.settings_service import SettingsService
from app.ui.components import MessageRole
from app.ui.main_window import MainWindow
from app.ui.speech_bridge import SpeechBridge
from app.ui.states import JarvisState

app = QApplication.instance() or QApplication([])


def pump(seconds=0.0):
    end = time.monotonic() + seconds
    app.processEvents()
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


class TestFocusMode(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.config = Config(data_dir=Path(self._dir.name))
        self.w = MainWindow(self.config)
        self.w.show()
        pump()
        self.addCleanup(self._dir.cleanup)
        self.addCleanup(self.w.close)
        self.vis = lambda widget: widget.isVisibleTo(self.w)

    def test_hides_chat_and_conversations_and_keeps_the_essentials(self):
        w = self.w
        w.set_focus_mode(True)
        self.assertFalse(any(self.vis(x) for x in (w.chat, w.sidebar, w.input_bar.input, w.input_bar.send_button)))
        self.assertTrue(all(self.vis(x) for x in (w.orb, w.header, w.status_bar, w.input_bar.mute_button, w.input_bar.mic_button, w.header.voice_button)))
        w.set_focus_mode(False)
        self.assertTrue(all(self.vis(x) for x in (w.chat, w.sidebar, w.input_bar.input, w.header.conversations_button)))

    def test_state_stays_visible_and_button_and_shortcut_toggle(self):
        w = self.w
        w.header.focus_button.click()
        self.assertTrue(w.focus_mode)
        w.set_state(JarvisState.LISTENING)
        self.assertIn("OUVINDO", w.status_bar._state.text().upper())
        w.toggle_focus_mode()  # o atalho Ctrl+Alt+H chama este método
        self.assertFalse(w.focus_mode)

    def test_reply_or_error_while_hidden_shows_a_caption_and_counts(self):
        w = self.w
        w.set_focus_mode(True)
        w.add_message(MessageRole.USER, "minha pergunta")
        self.assertFalse(self.vis(w.caption))
        w.add_message(MessageRole.JARVIS, "São três horas.")
        self.assertTrue(self.vis(w.caption))
        self.assertEqual(w.caption.text(), "São três horas.")
        w.add_message(MessageRole.SYSTEM, "A IA está sem chave. " * 30)
        self.assertTrue(w.caption.text().startswith("Aviso: ") and w.caption.text().endswith("…") and len(w.caption.text()) < 240)
        self.assertIn("2 novas", w.header.focus_button.accessibleName())
        w.set_focus_mode(False)
        self.assertFalse(self.vis(w.caption))
        self.assertEqual(w.header.focus_button.accessibleName(), "Só o robô")
        self.assertEqual(w.chat._bubbles[-1]._text[:10], "A IA está ")  # nada se perdeu no chat

    def test_confirmation_request_stays_reachable(self):
        self.w.set_focus_mode(True)
        self.w.show_confirmation("p1", "Fechar o Bloco de Notas", 30)
        self.assertTrue(self.vis(self.w.confirm_bar))

    def test_sidebar_choice_survives_focus_mode(self):
        w = self.w
        w.set_sidebar_visible(False)
        w.set_focus_mode(True)
        w.set_focus_mode(False)
        self.assertFalse(self.vis(w.sidebar))
        w.set_sidebar_visible(True)
        w.set_focus_mode(True)
        w.set_sidebar_visible(True)
        self.assertFalse(self.vis(w.sidebar))  # escondida enquanto em foco
        w.set_focus_mode(False)
        self.assertTrue(self.vis(w.sidebar))

    def test_robot_gets_the_space_in_both_layouts(self):
        w = self.w
        for width in (700, 1300):
            w.resize(width, 800)
            pump(0.05)
            before = w.orb.height() * w.orb.width()
            w.set_focus_mode(True)
            w.set_fullscreen(False)
            pump(0.05)
            self.assertGreater(w.orb.height() * w.orb.width(), before * 1.3)
            w.set_focus_mode(False)

    def test_escape_stops_speech_first_then_leaves_focus(self):
        calls = []
        speaking = [True]
        tts = SimpleNamespace(stop=lambda: calls.append("stop"), is_speaking=lambda: speaking[0])
        bridge = SimpleNamespace(_window=self.w, _tts=tts)
        self.w.set_focus_mode(True)
        SpeechBridge._on_escape(bridge)
        self.assertEqual((calls, self.w.focus_mode), (["stop"], True))
        speaking[0] = False
        SpeechBridge._on_escape(bridge)
        self.assertFalse(self.w.focus_mode)
        SpeechBridge._on_escape(bridge)  # fora do foco, Esc continua parando a fala como antes
        self.assertEqual(calls, ["stop", "stop"])

    def test_choice_is_remembered_in_settings(self):
        settings = SettingsService(self.config)
        self.w.focus_mode_changed.connect(lambda v: settings.set("ui.focus_mode", v))
        settings.subscribe("ui.focus_mode", lambda _k, v: self.w.set_focus_mode(v))
        self.assertFalse(settings.value("ui.focus_mode"))
        self.w.set_focus_mode(True)
        self.assertTrue(SettingsService(Config.load(data_dir=Path(self._dir.name))).value("ui.focus_mode"))
        settings.set("ui.focus_mode", False)
        self.assertFalse(self.w.focus_mode)


class FakeHistory:
    def __init__(self): self.count, self.active_id = 0, "c1"
    def list_conversations(self):
        return [SimpleNamespace(id="c1", title="Conversa", updated_at="2026-12-11T10:00:00", message_count=self.count)]


class FakeAssistant(QObject):
    processing_started = Signal(str, str)
    response_ready = Signal(str, str, str, object)
    failed = Signal(str, str, str, bool, bool)
    action_result = Signal(str, str, str)


class TestMessageCounter(unittest.TestCase):
    def test_counter_follows_new_messages_without_switching_conversation(self):
        from app.ui.conversation_controller import ConversationController
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        w = MainWindow(Config(data_dir=Path(d.name)))
        self.addCleanup(w.close)
        history, assistant = FakeHistory(), FakeAssistant()
        ConversationController(w, w.sidebar, history, assistant, None, 50)
        self.assertIn("0 msg", w.sidebar.list.item(0).text())
        history.count = 2
        assistant.response_ready.emit("s1", "oi", "local", {})
        pump(0.6)
        self.assertIn("2 msg", w.sidebar.list.item(0).text())
        history.count = 3
        assistant.failed.emit("s2", "x", "erro", False, False)
        pump(0.6)
        self.assertIn("3 msg", w.sidebar.list.item(0).text())


if __name__ == "__main__":
    unittest.main()
