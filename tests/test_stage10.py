"""Testes essenciais da Etapa 10 (avatar ROBOT_EYE / CLASSIC_ORB). Relógio simulado: nada espera minutos de verdade."""
import ast
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from app.core.config import Config
from app.services.settings_service import SettingsService
from app.ui.components.avatar_view import AvatarView
from app.ui.components.robot_eye import FRAME_MS, PERSONALITY_S, WAKE_S, RobotEye
from app.ui.main_window import MainWindow
from app.ui.states import JarvisState as S


class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t
    def advance(self, s): self.t += s


def mean_rgb(img: QImage):
    img = img.convertToFormat(QImage.Format.Format_RGB32)
    n = r = g = b = 0
    for y in range(0, img.height(), 4):
        for x in range(0, img.width(), 4):
            px = img.pixel(x, y)
            r, g, b, n = r + ((px >> 16) & 255), g + ((px >> 8) & 255), b + (px & 255), n + 1
    return r / n, g / n, b / n


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._fin = []
        self.addCleanup(self._done)

    def _done(self):
        for f in reversed(self._fin):
            f()
        self.app.processEvents()
        self._tmp.cleanup()

    def robot(self, show=True):
        self.clock = Clock()
        r = RobotEye(clock=self.clock)
        r.setStyleSheet('background:#04070d')  # o fundo escuro do Jarvis (a média da imagem não pode ser dominada pelo cinza padrão)
        r.resize(300, 300)
        if show:
            r.show()
        self._fin.append(lambda: (r.close(), r.deleteLater()))
        return r

    def config(self, ui=None):
        d = self.tmp / "cfg"
        d.mkdir(exist_ok=True)
        if ui is not None:
            import json
            (d / "settings.json").write_text(json.dumps({"ui": ui}), encoding="utf-8")
        return Config.load(data_dir=d, env_file=d / ".env")

    def window(self, ui=None):
        w = MainWindow(self.config(ui))
        w.show()
        self._fin.append(lambda: (w.close(), w.deleteLater()))
        return w


class TestVisualModes(Base):
    def test_real_states_map_to_visual_modes(self):
        r = self.robot()
        seen = {}
        for st in (S.IDLE, S.LISTENING, S.THINKING, S.SPEAKING, S.ERROR, S.OFFLINE):
            r.set_state(st)
            seen[st.name] = r.visual_mode()
        self.assertEqual(seen, {"IDLE": "IDLE", "LISTENING": "LISTENING", "THINKING": "THINKING", "SPEAKING": "SPEAKING", "ERROR": "ALERT", "OFFLINE": "ALERT"})
        r.set_state(S.THINKING)
        r.set_state(S.IDLE)  # terminou ou falhou: não fica preso em THINKING
        self.assertNotEqual(r.visual_mode(), "THINKING")

    def test_alert_stays_until_state_changes_and_is_not_triggered_by_normal_states(self):
        r = self.robot()
        r.set_state(S.ERROR)
        self.clock.advance(600)
        r.advance()
        self.assertEqual((r.visual_mode(), r.hibernating), ("ALERT", False))  # alerta ativo nunca hiberna
        r.set_state(S.IDLE)
        self.assertEqual(r.visual_mode(), "IDLE")

    def test_personality_is_brief_and_lower_priority(self):
        r = self.robot()
        r.set_state(S.THINKING)
        r.set_state(S.IDLE)  # resposta entregue: breve expressão
        self.assertEqual(r.visual_mode(), "PERSONALITY")
        self.clock.advance(PERSONALITY_S + 0.1)
        self.assertEqual(r.advance(), "IDLE")
        r.trigger_personality()
        r.set_state(S.LISTENING)  # estado operacional tem prioridade
        self.assertEqual(r.visual_mode(), "LISTENING")
        r2 = self.robot()
        r2.set_state(S.ERROR)
        r2.trigger_personality()  # com alerta, não vale
        self.assertEqual(r2.visual_mode(), "ALERT")


class TestHibernation(Base):
    def test_dim_then_hibernate_at_default_times_from_last_activity(self):
        r = self.robot()
        self.clock.advance(119)
        self.assertEqual((r.advance(), r._params(self.clock())[1]), ("IDLE", 1.0))
        self.clock.advance(61)  # 3 min: escurecendo, ainda não hiberna
        mode, bright, *_ = r._params(self.clock())
        self.assertEqual(mode, "IDLE")
        self.assertTrue(0.38 <= bright < 1.0)
        self.clock.advance(119)  # 4 min 59 s
        self.assertEqual(r.advance(), "IDLE")
        self.clock.advance(2)  # 5 min
        self.assertEqual(r.advance(), "HIBERNATING")
        r.notify_activity()  # a contagem parte da ÚLTIMA atividade, não do início do app
        self.clock.advance(WAKE_S + 0.1)
        r.advance()
        self.clock.advance(298)  # 299,5 s desde a ÚLTIMA atividade
        self.assertEqual(r.advance(), "IDLE")
        self.clock.advance(2)
        self.assertEqual(r.advance(), "HIBERNATING")

    def test_times_are_configurable_and_active_states_never_hibernate(self):
        r = self.robot()
        r.set_idle_timings(10, 30)
        self.clock.advance(31)
        self.assertEqual(r.advance(), "HIBERNATING")
        r2 = self.robot()
        r2.set_idle_timings(10, 30)
        r2.set_state(S.LISTENING)
        self.clock.advance(5000)
        self.assertEqual((r2.advance(), r2.hibernating), ("LISTENING", False))
        r3 = self.robot()
        r3.set_idle_timings(1, 2)  # valores absurdos são corrigidos (dim>=5 s, sleep>=dim+10)
        self.assertEqual((r3._dim_s, r3._sleep_s), (5.0, 15.0))

    def test_microphone_waiting_for_wake_word_does_not_prevent_hibernation(self):
        # esperar a palavra de ativação é o estado IDLE do app (ver voice_bridge): o microfone ativo não impede a hibernação visual
        r = self.robot()
        r.set_state(S.IDLE)
        self.clock.advance(301)
        self.assertEqual(r.advance(), "HIBERNATING")

    def test_hibernating_image_is_much_darker_and_slower(self):
        r = self.robot()
        idle = mean_rgb(r.grab().toImage())
        self.clock.advance(400)
        r.advance()
        hib = mean_rgb(r.grab().toImage())
        self.assertLess(sum(hib), sum(idle) * 0.8)
        self.assertEqual(r._interval(self.clock()), FRAME_MS["HIBERNATING"])  # menos quadros por segundo: economia de CPU


class TestWaking(Base):
    def hibernated(self):
        r = self.robot()
        self.clock.advance(400)
        r.advance()
        self.assertTrue(r.hibernating)
        return r

    def test_typed_message_wakes_smoothly_then_follows_the_real_state(self):
        r = self.hibernated()
        r.notify_activity()  # mensagem digitada
        self.assertEqual(r.visual_mode(), "WAKING")
        levels = []
        for dt in (0.0, 0.3, 0.6, 0.9, 1.2):
            self.clock.t = r._wake_start + dt
            levels.append(r._params(self.clock.t)[1])
        self.assertEqual(levels, sorted(levels))  # só sobe
        self.assertLess(levels[0], 0.4)  # começa quase apagado: sem ligar tudo de uma vez
        self.assertGreater(levels[-1], 0.85)
        r.set_state(S.THINKING)  # o processamento começou: acompanha o estado real
        self.assertEqual(r.visual_mode(), "THINKING")
        self.clock.advance(WAKE_S + 0.2)
        self.assertEqual(r.advance(), "THINKING")

    def test_voice_activation_goes_to_listening_only_if_the_system_really_listens(self):
        r = self.hibernated()
        r.set_state(S.LISTENING)  # o reconhecimento de voz detectou "Ei, Jarvis" e entrou em escuta
        self.assertEqual((r.visual_mode(), r.hibernating), ("LISTENING", False))
        r2 = self.hibernated()
        r2.notify_activity()  # atividade sem escuta real (ex.: microfone desativado): NÃO finge LISTENING nem THINKING
        self.assertEqual(r2.visual_mode(), "WAKING")
        self.clock.advance(WAKE_S + 0.1)
        self.assertEqual(r2.advance(), "IDLE")

    def test_new_activity_during_waking_does_not_stack_transitions(self):
        r = self.hibernated()
        r.notify_activity()
        t0 = r._wake_start
        self.clock.advance(0.5)
        r.notify_activity()
        self.assertEqual(r._wake_start, t0)  # continua a MESMA transição (não reinicia nem duplica)


class TestLifecycle(Base):
    def test_single_timer_only_while_visible_and_stops_on_close(self):
        r = self.robot()
        self.assertTrue(r.timer_active)
        for st in (S.LISTENING, S.THINKING, S.SPEAKING, S.IDLE, S.ERROR, S.IDLE) * 20:
            r.set_state(st)
        self.assertEqual(len(r.findChildren(QTimer)), 1)  # nenhum timer extra por troca de estado
        self.assertEqual(r.frame_interval, FRAME_MS["IDLE"])
        self.clock.advance(130)
        r.advance()
        r._reschedule()
        self.assertEqual(r.frame_interval, FRAME_MS["DIM"])
        r.hide()
        self.assertFalse(r.timer_active)
        r.show()
        self.assertTrue(r.timer_active)
        r.close()
        self.assertFalse(r.timer_active)

    def test_only_the_visible_avatar_animates_and_switching_keeps_one_timer_each(self):
        av = AvatarView("ROBOT_EYE")
        av.resize(300, 300)
        av.show()
        self._fin.append(lambda: (av.close(), av.deleteLater()))
        self.assertEqual((av.robot.timer_active, av.classic._timer.isActive()), (True, False))
        for _ in range(5):
            self.assertTrue(av.set_style("CLASSIC_ORB"))
            self.assertTrue(av.set_style("ROBOT_EYE"))
        self.assertEqual((av.robot.timer_active, av.classic._timer.isActive()), (True, False))
        av.set_style("CLASSIC_ORB")
        self.assertEqual((av.robot.timer_active, av.classic._timer.isActive()), (False, True))
        self.assertFalse(av.set_style("INEXISTENTE"))
        self.assertEqual(av.style_name, "CLASSIC_ORB")  # valor inválido não muda nada
        self.assertEqual(len(av.findChildren(QTimer)), 2)

    def test_closing_the_window_stops_graphics(self):
        w = self.window()
        w.orb.set_style("ROBOT_EYE")
        self.assertTrue(w.orb.robot.timer_active)
        w.close()
        self.app.processEvents()
        self.assertFalse(w.orb.robot.timer_active)
        self.assertFalse(w.orb.classic._timer.isActive())

    def test_visual_code_does_not_touch_voice_ai_or_services(self):
        for name in ("robot_eye.py", "robot_3d.py", "avatar_view.py"):
            tree = ast.parse((Path(__file__).resolve().parents[1] / "app/ui/components" / name).read_text(encoding="utf-8"))
            mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            self.assertFalse([m for m in mods if "services" in m or "anthropic" in m or "sounddevice" in m or "voice" in m or "urllib" in m or "socket" in m], (name, mods))


class TestSelectionAndIntegration(Base):
    def test_starts_with_configured_avatar_and_invalid_value_uses_default(self):
        self.assertEqual(self.window().orb.style_name, "ROBOT_3D")
        self.assertEqual(self.window({"avatar": "CLASSIC_ORB"}).orb.style_name, "CLASSIC_ORB")
        self.assertEqual(self.window({"avatar": "lixo", "idle_dim_s": "x", "idle_sleep_s": None}).orb.style_name, "ROBOT_3D")

    def test_switching_is_live_persistent_and_changes_nothing_else(self):
        cfg = self.config()
        s = SettingsService(cfg)
        w = MainWindow(cfg)
        w.show()
        self._fin.append(lambda: (w.close(), w.deleteLater()))
        s.subscribe("ui.avatar", lambda _k, v: w.orb.set_style(v))
        s.subscribe("ui.idle_", lambda _k, _v: w.orb.set_idle_timings(s.value("ui.idle_dim_s"), s.value("ui.idle_sleep_s")))
        w.set_state(S.LISTENING)
        self.assertTrue(s.set("ui.avatar", "CLASSIC_ORB").ok)
        self.assertEqual((w.orb.style_name, w.orb.state, w.state), ("CLASSIC_ORB", S.LISTENING, S.LISTENING))  # o estado real segue igual
        self.assertTrue(w.orb.classic.isVisibleTo(w.orb))
        self.assertTrue(w.orb.classic.state is S.LISTENING)  # o orbe clássico continua funcionando
        self.assertFalse(s.set("ui.avatar", "ROBO").ok)
        self.assertTrue(s.set("ui.idle_sleep_s", 600).ok)
        self.assertEqual(w.orb.robot._sleep_s, 600.0)
        again = SettingsService(Config.load(data_dir=self.tmp / "cfg", env_file=self.tmp / "cfg" / ".env"))
        self.assertEqual((again.value("ui.avatar"), again.value("ui.idle_sleep_s")), ("CLASSIC_ORB", 600))
        self.assertEqual(MainWindow(self.config()).orb.style_name, "CLASSIC_ORB")  # restaurado ao reabrir

    def test_typed_message_wakes_the_robot_in_the_real_window(self):
        w = self.window()
        clock = Clock()
        w.orb.robot._clock = clock
        w.orb.robot._last_activity = clock()
        clock.advance(400)
        w.orb.robot.advance()
        self.assertTrue(w.orb.robot.hibernating)
        w.submit_text("oi", source="texto")  # sinal real da janela
        self.assertEqual(w.orb.robot.visual_mode(), "WAKING")

    def test_all_modes_render_at_small_and_large_sizes_with_distinct_colors(self):
        r = self.robot()
        for size in (140, 300, 700):
            r.resize(size, size)
            for st in (S.IDLE, S.LISTENING, S.THINKING, S.SPEAKING, S.ERROR, S.OFFLINE):
                r.set_state(st)
                img = r.grab().toImage()
                self.assertEqual((img.width(), img.height()), (size, size))
        r.resize(300, 300)
        r.set_state(S.IDLE)
        blue = mean_rgb(r.grab().toImage())
        r.set_state(S.ERROR)
        red = mean_rgb(r.grab().toImage())
        self.assertGreater(red[0] - red[2], blue[0] - blue[2] + 0.3)  # o alerta puxa para o vermelho/âmbar


if __name__ == "__main__":
    unittest.main()
