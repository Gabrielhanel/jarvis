"""Barra do modo mini (D): microfone, mudo, parar fala, expandir e fechar."""
from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget


class MiniBar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from PySide6.QtCore import Signal  # noqa: F401
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.mic_button = QPushButton("Mic")
        self.mic_button.setToolTip("Falar agora (escuta manual)")
        self.mute_button = QPushButton("● Ligado")
        self.mute_button.setObjectName("mute")
        self.mute_button.setCheckable(True)
        self.mute_button.setToolTip("Silencia o microfone (Ctrl+Alt+M)")
        self.stop_button = QPushButton("Parar fala")
        self.expand_button = QPushButton("⤢")
        self.expand_button.setToolTip("Voltar ao tamanho normal (Ctrl+1)")
        self.close_button = QPushButton("✕")
        self.close_button.setToolTip("Fechar o Jarvis")
        for b in (self.mic_button, self.mute_button, self.stop_button, self.expand_button, self.close_button):
            b.setObjectName(b.objectName() or "miniBtn")
            b.setStyleSheet("padding: 5px 9px;")
            row.addWidget(b)
        for b in (self.expand_button, self.close_button):
            b.setFixedWidth(34)

    def set_muted(self, muted: bool) -> None:
        self.mute_button.setChecked(bool(muted))
        self.mute_button.setText("● MUDO" if muted else "● Ligado")
