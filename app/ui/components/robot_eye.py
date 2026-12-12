"""ROBOT_EYE: robô esférico mecânico com olho central, desenhado com QPainter (sem imagens, sem dependências, sem rede/IA).

Não é uma máquina de estados nova: o modo visual é DERIVADO do estado real (JarvisState, já mantido pelas pontes de voz/TTS/IA) mais
três coisas locais e só visuais: tempo de inatividade (escurece e hiberna), a transição WAKING e o pulso transitório PERSONALITY.
Hibernar NÃO toca em microfone, STT, palavra de ativação, TTS, IA ou integrações. Não existe nível de áudio no projeto: LISTENING e
SPEAKING seguem os eventos reais de início/fim, com animação suave enquanto durarem."""
from __future__ import annotations

import math
import time
from typing import Callable

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QSizePolicy, QWidget

from app.ui.states import JarvisState as S

CYAN, RED, AMBER = (28, 160, 255), (255, 70, 56), (255, 168, 24)
WAKE_S, PERSONALITY_S = 1.4, 2.4
RING_SPEED = {"IDLE": 1.0, "LISTENING": 1.6, "THINKING": 2.8, "SPEAKING": 1.4, "PERSONALITY": 1.8, "ALERT": 0.45, "HIBERNATING": 0.03, "WAKING": 0.5}
FLOAT_AMP = {"IDLE": 1.0, "LISTENING": 0.7, "THINKING": 0.8, "SPEAKING": 0.9, "PERSONALITY": 1.0, "ALERT": 0.3, "HIBERNATING": 0.06, "WAKING": 0.5}
FRAME_MS = {"IDLE": 40, "DIM": 66, "HIBERNATING": 125, "ACTIVE": 33}  # hibernando: ~8 quadros/s (economia de CPU)


def round_pen(color: QColor, width: float) -> QPen:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def rgba(rgb, a: float = 1.0) -> QColor:
    return QColor(rgb[0], rgb[1], rgb[2], max(0, min(255, int(255 * a))))


class RobotEye(QWidget):
    def __init__(self, parent: QWidget | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__(parent)
        self._clock = clock
        self._state = S.IDLE
        self._dim_s, self._sleep_s = 120.0, 300.0
        self._last_activity = clock()
        self._hibernating, self._wake_start, self._personality_until = False, None, 0.0
        self._anim = QElapsedTimer()
        self._anim.start()
        self._timer = QTimer(self)  # UM só timer por avatar
        self._timer.timeout.connect(self._tick)
        self.setMinimumSize(140, 140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    # ---------------- API (mesma do JarvisOrb + extras visuais) ----------------
    @property
    def state(self) -> S:
        return self._state

    def set_state(self, state) -> None:
        new = S.coerce(state)
        finished = new is S.IDLE and self._state in (S.THINKING, S.SPEAKING)  # uma resposta acabou de ser entregue
        if new is S.IDLE and self._state is not S.IDLE:
            self._last_activity = self._clock()  # a contagem de inatividade recomeça aqui
        self._state = new
        if new in (S.LISTENING, S.THINKING, S.SPEAKING, S.ERROR):
            self.notify_activity()
        if finished:
            self.trigger_personality()  # breve expressão de "tarefa concluída"; estados prioritários a interrompem
        self._reschedule()
        self.update()

    def set_idle_timings(self, dim_s: float, sleep_s: float) -> None:
        self._dim_s = max(5.0, float(dim_s))
        self._sleep_s = max(self._dim_s + 10.0, float(sleep_s))
        self._reschedule()

    def notify_activity(self) -> None:
        """Atividade relevante (mensagem digitada, voz, resposta): zera a inatividade e, se hibernava, inicia o WAKING."""
        now = self._clock()
        self._last_activity = now
        if self._hibernating:
            self._hibernating, self._wake_start = False, now
        self._reschedule()

    def trigger_personality(self) -> None:
        """Pulso expressivo breve. Só vale com o robô em repouso: Escuta/Processamento/Fala/Alerta têm prioridade."""
        if self._state is S.IDLE and not self._hibernating:
            self._personality_until = self._clock() + PERSONALITY_S
            self._reschedule()

    @property
    def hibernating(self) -> bool:
        return self._hibernating

    def idle_seconds(self, now: float | None = None) -> float:
        return (now if now is not None else self._clock()) - self._last_activity

    def visual_mode(self, now: float | None = None) -> str:
        now = self._clock() if now is None else now
        if self._state in (S.ERROR, S.OFFLINE):
            return "ALERT"
        if self._state is not S.IDLE:
            return self._state.name
        if self._wake_start is not None and now - self._wake_start < WAKE_S:
            return "WAKING"
        if self._hibernating:
            return "HIBERNATING"
        return "PERSONALITY" if now < self._personality_until else "IDLE"

    def advance(self, now: float | None = None) -> str:
        """Atualiza hibernação e despertar para o instante `now` (o timer chama isto; os testes também). Devolve o modo visual."""
        now = self._clock() if now is None else now
        if self._state is S.IDLE and not self._hibernating and now - self._last_activity >= self._sleep_s:
            self._hibernating = True
        if self._wake_start is not None and now - self._wake_start >= WAKE_S:
            self._wake_start = None
        return self.visual_mode(now)

    @property
    def timer_active(self) -> bool:
        return self._timer.isActive()

    @property
    def frame_interval(self) -> int:
        return self._timer.interval()

    # ---------------- ciclo de vida do timer (um só; só roda visível) ----------------
    def _interval(self, now: float) -> int:
        if self._state is not S.IDLE:
            return FRAME_MS["ACTIVE"]
        if self._hibernating:
            return FRAME_MS["HIBERNATING"]
        return FRAME_MS["DIM"] if now - self._last_activity >= self._dim_s else FRAME_MS["IDLE"]

    def _reschedule(self) -> None:
        if not self.isVisible():
            return
        interval = self._interval(self._clock())
        if self._timer.interval() != interval:
            self._timer.setInterval(interval)
        if not self._timer.isActive():
            self._timer.start()

    def _tick(self) -> None:
        self.advance()
        self._reschedule()
        self.update()

    def showEvent(self, event) -> None:  # noqa: N802
        self._reschedule()
        super().showEvent(event)

    def hideEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()  # escondido (ou outro avatar em uso): custo zero
        super().hideEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()
        super().closeEvent(event)

    # ---------------- desenho ----------------
    def _params(self, now: float):
        mode = self.advance(now)
        idle = self.idle_seconds(now) if self._state is S.IDLE else 0.0
        dim = 1.0 if idle < self._dim_s else max(0.38, 1.0 - 0.62 * (idle - self._dim_s) / max(1.0, self._sleep_s - self._dim_s))
        bright = 0.2 if mode == "HIBERNATING" else dim
        wake = 1.0 if self._wake_start is None else min(1.0, (now - self._wake_start) / WAKE_S)
        if self._wake_start is not None:
            bright = 0.2 + 0.8 * (wake * wake * (3 - 2 * wake)) * (bright if mode != "WAKING" else 1.0)  # sobe suave, sem ligar de uma vez
        speed = RING_SPEED[mode] if mode != "WAKING" else 0.03 + 0.97 * wake
        amp = FLOAT_AMP[mode] if mode != "WAKING" else 0.06 + 0.94 * wake
        return mode, bright, speed, amp

    def paintEvent(self, event) -> None:  # noqa: N802
        now, t = self._clock(), self._anim.elapsed() / 1000.0
        mode, bright, speed, amp = self._params(now)
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        s = min(self.width(), self.height())
        R = s * 0.255
        c = QPointF(self.width() / 2, self.height() / 2 + s * 0.01 + math.sin(t * 1.15) * s * 0.012 * amp)
        yaw = (0.20 * math.sin(t * 0.37) + 0.08 * math.sin(t * 0.91 + 1)) * amp
        pitch = 0.10 * math.sin(t * 0.53 + 2) * amp
        roll = 0.0
        eye_rgb, eye_i = CYAN, 0.8
        if mode == "LISTENING":
            yaw, eye_i = yaw * 0.5 + 0.06 * math.sin(t * 2.3), 0.92 + 0.08 * math.sin(t * 6.0)
        elif mode == "THINKING":
            eye_i = 0.78 + 0.17 * math.sin(t * 3.1) * math.sin(t * 0.9 + 1)
        elif mode == "SPEAKING":
            eye_i = 0.62 + 0.38 * abs(math.sin(t * 7.3) * math.sin(t * 2.9 + 0.7)) ** 0.7
        elif mode == "PERSONALITY":
            k = (now - (self._personality_until - PERSONALITY_S)) / PERSONALITY_S
            roll, eye_i, yaw = 0.11 * math.sin(k * math.pi * 2.0) * math.sin(k * math.pi), 0.85 + 0.15 * math.sin(k * math.pi * 3), yaw + 0.18 * math.sin(k * math.pi)
        elif mode == "ALERT":
            eye_rgb = RED if self._state is S.ERROR else AMBER
            eye_i = 0.72 + 0.22 * (0.5 + 0.5 * math.sin(t * 2.4))
        elif mode == "HIBERNATING":
            eye_i = 0.18 + 0.05 * math.sin(t * 1.0)
        else:  # IDLE e WAKING
            eye_i = 0.72 + 0.14 * math.sin(t * 2 * math.pi / 3.4)
        eye_i *= bright
        self._draw_halo(p, c, R, eye_rgb, eye_i)
        p.save()
        p.translate(c)
        p.rotate(math.degrees(roll))
        p.translate(-c)
        rings = self._rings(R)
        for ring in rings:
            self._draw_ring(p, c, ring, t * speed, False, bright, eye_rgb)
        self._draw_body(p, c, R, yaw, pitch, bright, eye_rgb, t)
        fc, Rf = self._draw_face(p, c, R, yaw, pitch, bright)
        self._draw_eye(p, fc, Rf, eye_rgb, eye_i, mode, t, now)
        for ring in rings:
            self._draw_ring(p, c, ring, t * speed, True, bright, eye_rgb)
        p.restore()
        if mode == "ALERT":
            self._draw_alert(p, c, R, eye_rgb, t)
        p.end()

    @staticmethod
    def _rings(R):
        # (raio X, inclinação, rotação na tela, velocidade das luzes, nº de luzes, espessura, deslocamento vertical)
        return [(R * 1.62, 0.26, -11.0, 0.55, 5, R * 0.07, R * 0.18), (R * 1.22, 0.50, 24.0, -0.9, 4, R * 0.05, -R * 0.02), (R * 0.88, 0.14, 0.0, 1.3, 3, R * 0.075, R * 1.02)]

    def _draw_halo(self, p, c, R, rgb, i):
        g = QRadialGradient(c, R * 2.3)
        g.setColorAt(0.0, rgba(rgb, 0.16 * i))
        g.setColorAt(0.5, rgba(rgb, 0.05 * i))
        g.setColorAt(1.0, rgba(rgb, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(c, R * 2.3, R * 2.3)

    def _draw_ring(self, p, c, ring, phase, front, bright, rgb):
        rx, incl, rot, spd, n, w, dy = ring
        ry = rx * incl
        p.save()
        p.translate(c.x(), c.y() + dy)
        p.rotate(rot + 4.0 * math.sin(phase * 0.2))
        pts = 72
        path = QPainterPath()
        started = False
        for k in range(pts + 1):
            a = 2 * math.pi * k / pts
            if (math.sin(a) > 0) == front:  # sen>0: lado da frente (depois do corpo); senão, atrás (antes do corpo)
                x, y = rx * math.cos(a), ry * math.sin(a)
                if not started:
                    path.moveTo(x, y)
                    started = True
                else:
                    path.lineTo(x, y)
            else:
                started = False
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(round_pen(QColor(18, 22, 30, 235), w))  # banda grafite
        p.drawPath(path)
        p.setPen(QPen(rgba((120, 135, 150), 0.35), max(1.0, w * 0.18)))
        p.drawPath(path)  # brilho metálico no aro
        for j in range(n):  # luzes que viajam pelo anel
            a = phase * spd + 2 * math.pi * j / n
            if (math.sin(a) > 0) != front:
                continue
            dash = QPainterPath()  # luz em forma de traço, acompanhando a curvatura do anel
            for m in range(6):
                b = a - 0.11 + 0.22 * m / 5
                (dash.lineTo if m else dash.moveTo)(rx * math.cos(b), ry * math.sin(b))
            self._glow_stroke(p, dash, w * 0.34, rgb, 0.95 * (0.2 + 0.8 * bright))
        p.restore()

    def _draw_body(self, p, c, R, yaw, pitch, bright, rgb, t):
        circle = QPainterPath()
        circle.addEllipse(c, R, R)
        g = QRadialGradient(QPointF(c.x() - R * 0.38, c.y() - R * 0.45), R * 1.5)
        g.setColorAt(0.0, QColor(236, 240, 244))
        g.setColorAt(0.45, QColor(168, 176, 186))
        g.setColorAt(0.8, QColor(86, 92, 104))
        g.setColorAt(1.0, QColor(28, 32, 40))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawPath(circle)
        p.save()
        p.setClipPath(circle)
        ox, oy = -yaw * R * 0.5, -pitch * R * 0.4  # paralaxe: as placas se deslocam de forma oposta à face
        for (dx, dy, rad, tone) in ((-0.66, 0.02, 0.66, 214), (-0.15, -0.84, 0.5, 150), (-0.34, 0.86, 0.58, 118), (0.86, 0.46, 0.4, 168)):
            pl = QPainterPath()
            pl.addEllipse(QPointF(c.x() + (dx * R + ox), c.y() + dy * R + oy), rad * R, rad * R)
            pl = pl.intersected(circle)
            gp = QLinearGradient(c.x() - R, c.y() - R, c.x() + R, c.y() + R)
            gp.setColorAt(0.0, QColor(tone + 28, tone + 32, tone + 38))
            gp.setColorAt(1.0, QColor(tone - 55, tone - 52, tone - 44))
            p.setBrush(gp)
            p.setPen(QPen(QColor(24, 28, 36, 230), max(1.2, R * 0.022)))
            p.drawPath(pl)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(20, 24, 32, 170), max(1.0, R * 0.014)))
        for ang in (0.55, -0.6):  # meridianos (só a metade visível)
            sx = math.sin(ang + yaw * 0.9)
            rect = QRectF(c.x() - R * abs(sx), c.y() - R, 2 * R * abs(sx), 2 * R)
            path = QPainterPath()
            path.arcMoveTo(rect, 90)
            path.arcTo(rect, 90, -180 if sx > 0 else 180)
            p.drawPath(path)
        for lat in (-0.55, 0.12, 0.62):  # paralelos
            rr = R * math.sqrt(max(0.0, 1 - lat * lat))
            yy = c.y() + lat * R - pitch * R * 0.2
            p.drawArc(QRectF(c.x() - rr, yy - rr * 0.22, 2 * rr, rr * 0.44), 180 * 16, 180 * 16)
        pulse = 0.55 + 0.45 * math.sin(t * 1.6)  # fendas luminosas laterais (como na referência)
        p.setPen(Qt.PenStyle.NoPen)
        for (dx, dy, w_, h_) in ((-0.80, -0.20, 0.20, 0.05), (-0.78, -0.08, 0.14, 0.035)):
            rect = QRectF(c.x() + dx * R + ox * 0.3, c.y() + dy * R, w_ * R, h_ * R)
            p.setBrush(rgba(rgb, 0.20 * bright * pulse))
            p.drawRoundedRect(rect.adjusted(-R * 0.03, -R * 0.03, R * 0.03, R * 0.03), R * 0.04, R * 0.04)
            p.setBrush(rgba((200, 240, 255), (0.35 + 0.5 * pulse) * bright))
            p.drawRoundedRect(rect, R * 0.025, R * 0.025)
        p.setBrush(QColor(30, 34, 42, 200))
        for k in range(4):  # grelhas de ventilação
            p.drawRoundedRect(QRectF(c.x() - R * 0.72 + ox * 0.2, c.y() + R * 0.46 + k * R * 0.05, R * 0.3, R * 0.025), 2, 2)
        spec = QRadialGradient(QPointF(c.x() - R * 0.45, c.y() - R * 0.55), R * 0.55)  # reflexo especular
        spec.setColorAt(0.0, QColor(255, 255, 255, 120))
        spec.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(spec)
        p.drawEllipse(QPointF(c.x() - R * 0.45, c.y() - R * 0.55), R * 0.55, R * 0.4)
        shade = QRadialGradient(c, R)  # escurece a borda para dar volume
        shade.setColorAt(0.7, QColor(0, 0, 0, 0))
        shade.setColorAt(1.0, QColor(0, 0, 0, 110))
        p.setBrush(shade)
        p.drawEllipse(c, R, R)
        if bright < 0.9:  # dimming/hibernação: o corpo também escurece
            p.setBrush(QColor(2, 6, 12, int(150 * (1 - bright))))
            p.drawEllipse(c, R, R)
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(10, 14, 20, 220), max(1.5, R * 0.03)))
        p.drawEllipse(c, R, R)

    def _draw_face(self, p, c, R, yaw, pitch, bright):
        fc = QPointF(c.x() + R * (0.22 + yaw * 0.28), c.y() - R * 0.02 + pitch * R * 0.25)
        Rf = R * 0.74
        sphere = QPainterPath()
        sphere.addEllipse(c, R * 0.985, R * 0.985)
        p.save()
        p.setClipPath(sphere)
        p.setPen(QPen(QColor(14, 18, 26), R * 0.07))  # aro metálico escuro
        g = QRadialGradient(QPointF(fc.x() - Rf * 0.25, fc.y() - Rf * 0.3), Rf * 1.3)
        g.setColorAt(0.0, QColor(26, 31, 42))
        g.setColorAt(0.6, QColor(8, 11, 16))
        g.setColorAt(1.0, QColor(2, 3, 6))
        p.setBrush(g)
        p.drawEllipse(fc, Rf, Rf)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(70, 82, 98, 140), max(1.0, R * 0.012)))
        p.drawEllipse(fc, Rf * 0.93, Rf * 0.93)
        gl = QPainterPath()  # reflexo vítreo em crescente
        gl.addEllipse(fc, Rf * 0.9, Rf * 0.9)
        cut = QPainterPath()
        cut.addEllipse(QPointF(fc.x() + Rf * 0.12, fc.y() + Rf * 0.14), Rf * 0.9, Rf * 0.9)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 34))
        p.drawPath(gl.subtracted(cut))
        rim = QPainterPath()  # luz de borda ciano na lateral esquerda do painel (como na referência)
        rect = QRectF(fc.x() - Rf * 1.01, fc.y() - Rf * 1.01, Rf * 2.02, Rf * 2.02)
        rim.arcMoveTo(rect, 110)
        rim.arcTo(rect, 110, 120)
        self._glow_stroke(p, rim, R * 0.018, CYAN, 0.55 * bright)
        p.restore()
        return fc, Rf

    def _draw_eye(self, p, fc, Rf, rgb, i, mode, t, now):
        ec = QPointF(fc.x(), fc.y() + Rf * 0.14)
        re = Rf * 0.36
        v = QPainterPath()  # marca angular em "V"
        v.moveTo(fc.x() - Rf * 0.20, fc.y() - Rf * 0.58)
        v.lineTo(fc.x() - Rf * 0.02, fc.y() - Rf * 0.40)
        v.lineTo(fc.x() + Rf * 0.20, fc.y() - Rf * 0.60)
        self._glow_stroke(p, v, Rf * 0.045, rgb, 0.85 * i + 0.1)
        p.setPen(Qt.PenStyle.NoPen)
        for side in (-1, 1):  # marcas laterais (reagem na escuta)
            for k in range(3):
                h = Rf * (0.05 + (0.07 * abs(math.sin(t * 6 + k * 1.7 + side)) if mode == "LISTENING" else 0.02))
                p.setBrush(rgba(rgb, 0.5 * i))
                p.drawRoundedRect(QRectF(ec.x() + side * Rf * 0.66 - 1.5, ec.y() - Rf * 0.12 + k * Rf * 0.1 - h / 2, 3, h), 1.5, 1.5)
        ring = QPainterPath()
        ring.addEllipse(ec, re, re)
        self._glow_stroke(p, ring, Rf * 0.085, rgb, i)
        aperture = 1.0 - (0.22 * math.sin((now % 2.4) * math.pi / 2.4) ** 2 if mode == "PERSONALITY" else 0.0)  # variação de abertura
        lens = QRadialGradient(QPointF(ec.x() - re * 0.25, ec.y() - re * 0.3), re)
        lens.setColorAt(0.0, QColor(18, 40, 62))
        lens.setColorAt(0.7, QColor(4, 8, 14))
        lens.setColorAt(1.0, QColor(0, 0, 0))
        p.setBrush(lens)
        p.drawEllipse(ec, re * 0.84, re * 0.84 * aperture)
        p.setBrush(rgba(rgb, 0.08 * i))
        p.drawEllipse(QPointF(ec.x() - re * 0.22, ec.y() - re * 0.26), re * 0.3, re * 0.16 * aperture)
        p.setBrush(QColor(2, 3, 6))
        p.drawEllipse(ec, re * 0.34, re * 0.34 * aperture)
        p.setBrush(QColor(255, 255, 255, int(110 * i)))
        p.drawEllipse(QPointF(ec.x() - re * 0.12, ec.y() - re * 0.14), re * 0.07, re * 0.05)
        if mode == "THINKING":  # segmentos internos girando + partículas em órbita
            for k in range(3):
                a0 = (t * (140 + 40 * k) + k * 120) % 360
                r_ = re * (0.52 + 0.1 * k)
                rect = QRectF(ec.x() - r_, ec.y() - r_, 2 * r_, 2 * r_)
                arc = QPainterPath()
                arc.arcMoveTo(rect, a0)
                arc.arcTo(rect, a0, 50)
                self._glow_stroke(p, arc, re * 0.05, rgb, 0.55 * i)
            for k in range(6):
                a = t * 2.4 * (1 + 0.15 * (k % 3)) + k * math.pi / 3
                p.setBrush(rgba(rgb, 0.9))
                p.drawEllipse(QPointF(ec.x() + math.cos(a) * re * 1.75, ec.y() + math.sin(a) * re * 1.2), re * 0.05, re * 0.05)
        elif mode == "SPEAKING":  # segmentos que acompanham a fala
            env = abs(math.sin(t * 7.3) * math.sin(t * 2.9 + 0.7)) ** 0.7
            for k in range(8):
                a = math.pi * 2 * k / 8 + t * 0.5
                r1, r2 = re * 1.22, re * (1.32 + 0.35 * env * abs(math.sin(t * 9 + k)))
                seg = QPainterPath()
                seg.moveTo(ec.x() + math.cos(a) * r1, ec.y() + math.sin(a) * r1)
                seg.lineTo(ec.x() + math.cos(a) * r2, ec.y() + math.sin(a) * r2)
                self._glow_stroke(p, seg, re * 0.07, rgb, 0.7 * i)
        elif mode == "LISTENING":  # ondas que se expandem a partir do olho
            for k in range(2):
                ph = ((t * 1.1) + k * 0.5) % 1.0
                rr = re * (1.2 + 0.9 * ph)
                w = QPainterPath()
                w.addEllipse(ec, rr, rr)
                self._glow_stroke(p, w, re * 0.03, rgb, 0.55 * (1 - ph) * i)

    @staticmethod
    def _glow_stroke(p, path, width, rgb, i):
        p.setBrush(Qt.BrushStyle.NoBrush)
        for mul, al in ((3.4, 0.07), (2.1, 0.14), (1.4, 0.32), (1.0, 1.0)):
            core = rgb if mul > 1.0 else tuple(min(255, int(x + (255 - x) * 0.28)) for x in rgb)
            p.setPen(round_pen(rgba(core, al * i), width * mul))
            p.drawPath(path)

    def _draw_alert(self, p, c, R, rgb, t):
        """Símbolo de atenção discreto (triângulo com !) ao lado do robô; não substitui a mensagem textual do erro."""
        x, y, w = c.x() + R * 1.05, c.y() - R * 1.0, R * 0.26
        tri = QPainterPath()
        tri.moveTo(x, y - w * 0.8)
        tri.lineTo(x + w * 0.9, y + w * 0.7)
        tri.lineTo(x - w * 0.9, y + w * 0.7)
        tri.closeSubpath()
        self._glow_stroke(p, tri, w * 0.10, rgb, 0.7 + 0.3 * math.sin(t * 2.4))
        bar = QPainterPath()
        bar.moveTo(x, y - w * 0.25)
        bar.lineTo(x, y + w * 0.2)
        self._glow_stroke(p, bar, w * 0.12, rgb, 0.9)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(rgb, 0.95))
        p.drawEllipse(QPointF(x, y + w * 0.45), w * 0.07, w * 0.07)
