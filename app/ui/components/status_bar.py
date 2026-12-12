"""Barra de status inferior: estado atual, mensagem de detalhe e informação lateral."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from app.ui.states import JarvisState
from app.ui.styles.theme import SPACING, STATE_COLORS


class StatusBar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(SPACING["md"])
        self._state = QLabel()
        self._state.setObjectName("statusState")
        self._message = QLabel()
        self._message.setObjectName("statusMessage")
        self._info = QLabel()
        self._info.setObjectName("statusInfo")
        row.addWidget(self._state)
        row.addWidget(self._message, 1)
        self._heard = QLabel()  # o que o microfone acabou de entender (só na tela)
        self._heard.setObjectName("statusHeard")
        self._heard.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._heard.setMaximumWidth(440)
        self._heard_timer = QTimer(self)
        self._heard_timer.setSingleShot(True)
        self._heard_timer.timeout.connect(lambda: self._heard.setText(""))
        row.addWidget(self._heard)
        row.addWidget(self._info)
        self.set_state(JarvisState.IDLE)

    def set_state(self, state: JarvisState) -> None:
        self._state.setText(f"● {state.label.upper()}")
        self._state.setStyleSheet(f"color: {STATE_COLORS[state]};")

    def set_message(self, text: str) -> None:
        self._message.setText(text)

    def set_heard(self, text: str, seconds: int = 30) -> None:
        """Mostra a última transcrição ou detecção por alguns segundos, cortada para caber."""
        shown = QFontMetrics(self._heard.font()).elidedText(" ".join(text.split()), Qt.TextElideMode.ElideRight, 430)
        self._heard.setText(shown)
        self._heard.setToolTip(text if shown != text else "")
        self._heard_timer.start(seconds * 1000)

    def set_info(self, text: str) -> None:
        self._info.setText(text)
