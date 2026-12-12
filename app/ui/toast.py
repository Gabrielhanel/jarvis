"""Aviso que aparece por alguns segundos sobre a janela e some sozinho (não ocupa o chat)."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QLabel, QWidget


class Toast(QLabel):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("toast")
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text: str, seconds: float | None = None) -> None:
        text = " ".join(text.split())
        text = text if len(text) <= 240 else text[:237].rstrip() + "…"
        self.setText(text)
        self.reposition()
        self.show()
        self.raise_()
        self._timer.start(int(1000 * (seconds or max(4.0, min(12.0, 0.055 * len(text))))))

    def reposition(self) -> None:
        p = self.parentWidget()
        width = max(240, min(560, p.width() - 80))
        self.setFixedWidth(width)
        self.adjustSize()
        self.move((p.width() - self.width()) // 2, max(8, p.height() - self.height() - 90))
