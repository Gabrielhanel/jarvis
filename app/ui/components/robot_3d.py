"""ROBOT_3D: o robô em Qt Quick 3D, girável com o mouse.

Não tem estado próprio: o modo visual (hibernar, acordar, personalidade...) continua sendo decidido pelo RobotEye, que também é
o plano B. Qualquer falha do 3D (sem tela, sem QtQuick3D, sem placa, modelo ausente) é registrada e o RobotEye aparece no lugar."""
from __future__ import annotations

import logging
import time
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

from app.ui.components.robot_eye import FLOAT_AMP, PERSONALITY_S, RING_SPEED, WAKE_S, RobotEye
from app.ui.states import JarvisState as S
from app.ui.styles.theme import COLORS

log = logging.getLogger("jarvis.ui")
SCENE = Path(__file__).resolve().parents[1] / "robot3d" / "cena.qml"
FRAME_MS = 33          # ~30 quadros/s
SLEEP_FRAME_MS = 125   # ~8 quadros/s hibernando
SLOW_FRAME_S = 0.15    # intervalo médio acima disto (menos de ~7 quadros/s)...
SLOW_WINDOW_S = 10.0   # ...sustentado por este tempo = desenho pesado demais para esta máquina


class SlowFrames:
    """Vigia o ritmo real dos quadros. O 3D é desenhado na thread da interface: se ele não dá conta, o app todo engasga."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._since, self._last, self._count = None, None, 0

    def add(self, now: float) -> bool:
        """Registra um quadro; True se a janela inteira ficou lenta."""
        if self._last is not None and now - self._last > 2.0:  # computador suspenso, janela presa: não é desempenho
            self.reset()
        self._last = now
        if self._since is None:
            self._since = now
            return False
        self._count += 1
        elapsed = now - self._since
        if elapsed < SLOW_WINDOW_S:
            return False
        slow = elapsed / self._count > SLOW_FRAME_S
        self._since, self._count = now, 0
        return slow


class Robot3D(QWidget):
    failed = Signal(str)  # motivo; quem contém este widget troca para o plano B

    def __init__(self, brain: RobotEye, parent: QWidget | None = None, scene: Path = SCENE) -> None:
        super().__init__(parent)
        self._brain = brain
        self._view = None
        self.failure = ""
        self.setMinimumSize(140, 140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._start = time.monotonic()
        self._slow = SlowFrames()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.tick)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        try:
            self._load(Path(scene), layout)
        except Exception as exc:  # noqa: BLE001 - o avatar nunca pode derrubar o app
            self._fail(str(exc) or type(exc).__name__)

    def _load(self, scene: Path, layout: QVBoxLayout) -> None:
        if QGuiApplication.platformName() in ("offscreen", "minimal"):
            raise RuntimeError("sem tela para desenhar 3D")
        if not scene.is_file():
            raise RuntimeError("arquivo da cena 3D não encontrado")
        from PySide6.QtQuickWidgets import QQuickWidget

        view = QQuickWidget()
        view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        view.setClearColor(QColor(COLORS["bg"]))
        view.sceneGraphError.connect(lambda _e, message: self._fail(f"gráficos: {message}"))
        view.setSource(QUrl.fromLocalFile(str(scene)))
        root = view.rootObject()
        if view.status() != QQuickWidget.Status.Ready or root is None:
            raise RuntimeError("; ".join(e.toString() for e in view.errors()) or "a cena 3D não carregou")
        if not root.property("pronto"):  # o modelo carrega junto com a cena; se falhou, é aqui que aparece
            view.deleteLater()
            raise RuntimeError("o modelo 3D não carregou")
        root.tocado.connect(self._touched)
        root.falhou.connect(self._fail)
        self._view = view
        layout.addWidget(view)

    @property
    def available(self) -> bool:
        return self._view is not None and not self.failure

    @property
    def scene(self):
        return None if self._view is None else self._view.rootObject()

    @property
    def timer_active(self) -> bool:
        return self._timer.isActive()

    @Slot(str)
    def _fail(self, reason: str) -> None:
        if self.failure:
            return
        self.failure = reason
        self._timer.stop()
        if self._view is not None:
            self._view.hide()
        log.warning("[UI] robô 3D indisponível; usando o robô desenhado. Motivo: %s", reason)
        self.failed.emit(reason)

    @Slot()
    def _touched(self) -> None:
        self._brain.notify_activity()  # o próximo quadro já sai acordado; não desenha aqui para não contar quadros a mais

    def tick(self) -> None:
        """Um quadro: pergunta o modo ao RobotEye e repassa à cena."""
        if not self.available:
            return
        brain = self._brain
        now = brain._clock()
        mode = brain.advance(now)
        wake = 1.0 if brain._wake_start is None else min(1.0, (now - brain._wake_start) / WAKE_S)
        pulse = min(1.0, max(0.0, 1.0 - (brain._personality_until - now) / PERSONALITY_S))
        idle = brain.idle_seconds(now) if brain.state is S.IDLE else 0.0
        dim = 1.0 if idle < brain._dim_s else max(0.38, 1.0 - 0.62 * (idle - brain._dim_s) / max(1.0, brain._sleep_s - brain._dim_s))
        waking = mode == "WAKING"
        root = self._view.rootObject()
        root.setProperty("modo", mode)
        root.setProperty("erro", brain.state is not S.OFFLINE)
        root.setProperty("atenuacao", dim)
        root.setProperty("velocidade", 0.03 + 0.97 * wake if waking else RING_SPEED[mode])
        root.setProperty("flutuacao", 0.06 + 0.94 * wake if waking else FLOAT_AMP[mode])
        root.setProperty("progresso", wake if waking else pulse)
        stamp = time.monotonic()
        root.setProperty("relogio", stamp - self._start)  # dispara a animação
        if mode == "HIBERNATING":
            self._slow.reset()  # ali o ritmo é lento de propósito
        elif self._timer.isActive() and self._slow.add(stamp):
            self._fail("desenho lento demais neste computador")
            return
        interval = SLEEP_FRAME_MS if mode == "HIBERNATING" else FRAME_MS
        if self._timer.interval() != interval:
            self._timer.setInterval(interval)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.available:
            self._timer.start(FRAME_MS)
            self.tick()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()  # escondido ou outro avatar em uso: custo zero
        self._slow.reset()
        super().hideEvent(event)
