"""Contêiner dos avatares: ROBOT_3D (padrão), ROBOT_EYE (Etapa 10, plano B do 3D) e CLASSIC_ORB (o orbe original). Mesma API do orbe,
então as pontes de voz/TTS/IA continuam chamando `set_state` como sempre. Só o avatar VISÍVEL anima (o outro fica parado, com o timer desligado); trocar não reinicia nada."""
from __future__ import annotations

import time
from typing import Callable

from PySide6.QtWidgets import QSizePolicy, QStackedLayout, QWidget

from app.ui.components.orb import JarvisOrb
from app.ui.components.robot_3d import Robot3D
from app.ui.components.robot_eye import RobotEye
from app.ui.states import JarvisState

CLASSIC_ORB, ROBOT_EYE, ROBOT_3D = "CLASSIC_ORB", "ROBOT_EYE", "ROBOT_3D"
AVATARS = (ROBOT_3D, ROBOT_EYE, CLASSIC_ORB)


class AvatarView(QWidget):
    def __init__(self, style: str = ROBOT_3D, parent: QWidget | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__(parent)
        self.classic, self.robot = JarvisOrb(), RobotEye(clock=clock)
        self.robot3d: Robot3D | None = None  # criado só quando escolhido
        self._stack = QStackedLayout(self)
        self._stack.setContentsMargins(0, 0, 0, 0)
        self._stack.addWidget(self.robot)
        self._stack.addWidget(self.classic)
        self.setMinimumSize(self.classic.minimumSize())
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._state, self._style = JarvisState.IDLE, ROBOT_3D
        self.set_style(style if style in AVATARS else ROBOT_3D)

    @property
    def style_name(self) -> str:
        return self._style

    @property
    def active(self) -> QWidget:
        if self._style == CLASSIC_ORB:
            return self.classic
        if self._style == ROBOT_3D and self.robot3d is not None and self.robot3d.available:
            return self.robot3d
        return self.robot

    @property
    def state(self) -> JarvisState:
        return self._state

    def set_style(self, style: str) -> bool:
        """Valor desconhecido NÃO muda nada e devolve False. Vale na hora, sem reiniciar."""
        if style not in AVATARS:
            return False
        self._style = style
        if style == ROBOT_3D and self.robot3d is None:
            self.robot3d = Robot3D(self.robot)
            self.robot3d.failed.connect(lambda _reason: self._show_active())
            self._stack.addWidget(self.robot3d)
        self.classic.set_state(self._state)
        self.robot.set_state(self._state)
        self._show_active()
        return True

    def _show_active(self) -> None:
        self._stack.setCurrentWidget(self.active)  # os outros ficam escondidos: os timers deles param

    def set_state(self, state) -> None:
        self._state = JarvisState.coerce(state)
        self.classic.set_state(self._state)
        self.robot.set_state(self._state)
        if self.active is self.robot3d:
            self.robot3d.tick()  # reage na hora, sem esperar o próximo quadro

    # extras visuais (só o robô os usa; para o orbe clássico não fazem nada)
    def notify_activity(self) -> None:
        self.robot.notify_activity()

    def personality(self) -> None:
        self.robot.trigger_personality()

    def set_idle_timings(self, dim_s, sleep_s) -> None:
        try:
            self.robot.set_idle_timings(float(dim_s), float(sleep_s))
        except (TypeError, ValueError):
            self.robot.set_idle_timings(120.0, 300.0)
