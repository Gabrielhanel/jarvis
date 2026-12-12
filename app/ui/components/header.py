"""Cabeçalho: nome, indicador de estado e botão de configurações (visual)."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.ui.states import JarvisState
from app.ui.styles.theme import SPACING, STATE_COLORS


class Header(QWidget):
    settings_clicked = Signal()
    voice_test_clicked = Signal()
    stop_speech_clicked = Signal()
    panels_clicked = Signal()
    conversations_clicked = Signal()
    morning_clicked = Signal()
    focus_clicked = Signal()
    chat_clicked = Signal()
    mini_clicked = Signal()

    def __init__(self, title: str = "JARVIS", subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(SPACING["md"])
        names = QVBoxLayout()
        names.setSpacing(0)
        self._title = QLabel(title)
        self._title.setObjectName("title")
        font = QFont(self._title.font())
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 8)
        self._title.setFont(font)
        self._subtitle = QLabel(subtitle)
        self._subtitle.setObjectName("subtitle")
        names.addWidget(self._title)
        names.addWidget(self._subtitle)
        self._badge = QLabel()
        self._badge.setObjectName("badge")
        self.settings_button = QPushButton("⚙")
        self.settings_button.setObjectName("settings")
        self.settings_button.setToolTip("Configurações")
        self.settings_button.setAccessibleName("Configurações")
        self._speaking = False
        self.voice_button = self._icon_button("♪", "Testar voz", "Fala uma frase de teste (local, sem IA). Esc interrompe a fala.")
        self.conversations_button = self._icon_button("☰", "Conversas", "Mostrar ou esconder a lista de conversas")
        self.panels_button = self._icon_button("▦", "Painéis", "Agenda, e-mails, notícias, tempo e configurações das integrações")
        self.morning_button = self._icon_button("☀", "Resumo da manhã", "Resumo da manhã: agenda, e-mails, notícias, clima e foco")
        self.focus_button = self._icon_button("⛶", "Só o robô", "Modo E (imersivo): só o robô, legenda e microfone. Ctrl+Alt+H ou Ctrl+2; Esc volta")
        self.chat_button = self._icon_button("▤", "Chat", "Abrir ou fechar a gaveta do chat (modo A)")
        self.mini_button = self._icon_button("▭", "Mini janela", "Modo D (mini): janela pequena flutuante com o robô. Ctrl+3; Ctrl+1 volta")
        row.addLayout(names)
        row.addStretch(1)
        row.addWidget(self._badge, 0, Qt.AlignmentFlag.AlignVCenter)
        for b in (self.chat_button, self.conversations_button, self.morning_button, self.panels_button, self.focus_button, self.mini_button,
                  self.voice_button, self.settings_button):
            row.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
        self.settings_button.clicked.connect(self.settings_clicked)
        self.panels_button.clicked.connect(self.panels_clicked)
        self.conversations_button.clicked.connect(self.conversations_clicked)
        self.morning_button.clicked.connect(self.morning_clicked)
        self.focus_button.clicked.connect(self.focus_clicked)
        self.chat_button.clicked.connect(self.chat_clicked)
        self.mini_button.clicked.connect(self.mini_clicked)
        self.voice_button.clicked.connect(lambda: (self.stop_speech_clicked if self._speaking else self.voice_test_clicked).emit())
        self.set_state(JarvisState.IDLE)

    @staticmethod
    def _icon_button(glyph: str, name: str, tip: str) -> QPushButton:
        """Botão só com ícone; o rótulo aparece ao passar o mouse (e é lido por leitores de tela)."""
        b = QPushButton(glyph)
        b.setObjectName("settings")  # mesmo estilo quadrado do botão de configurações
        b.setToolTip(f"{name} — {tip}")
        b.setAccessibleName(name)
        return b

    def set_focus_mode(self, focus: bool, unread: int = 0) -> None:
        """No modo E ficam o estado, o botão de falar/parar, as configurações e o botão de voltar."""
        for b in (self.conversations_button, self.morning_button, self.panels_button, self.chat_button):
            b.setVisible(not focus)
        self.focus_button.setText(f"⛶ {unread}" if focus and unread else "⛶")
        name = ("Voltar ao chat" + (f" ({unread} nova{'s' if unread != 1 else ''})" if unread else "")) if focus else "Só o robô"
        self.focus_button.setAccessibleName(name)
        self.focus_button.setToolTip(name + (" — Esc ou Ctrl+Alt+H" if focus else " — Modo E (imersivo). Ctrl+Alt+H ou Ctrl+2"))

    def set_subtitle(self, text: str) -> None:
        self._subtitle.setText(text)

    def set_state(self, state: JarvisState) -> None:
        self._speaking = state is JarvisState.SPEAKING
        self.voice_button.setText("■" if self._speaking else "♪")
        self.voice_button.setAccessibleName("Parar fala" if self._speaking else "Testar voz")
        self._badge.setText(f'<span style="color:{STATE_COLORS[state]}">●</span>&nbsp; {state.label}')
