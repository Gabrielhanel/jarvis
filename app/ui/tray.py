"""Ícone na bandeja do Windows: mostrar/esconder, só o robô, mudo e sair. Opcional (configurações), e só liga se o sistema tiver bandeja.
Fechar a janela pode apenas escondê-la (ui.close_to_tray); "Sair" do menu encerra de verdade."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon


class TrayController(QObject):
    def __init__(self, window, icon: QIcon, voice=None) -> None:
        super().__init__(window)
        self._window, self._voice = window, voice
        self._close_to_tray, self._quitting, self._told = False, False, False
        self.available = QSystemTrayIcon.isSystemTrayAvailable()
        self.tray = QSystemTrayIcon(icon, window)
        self.tray.setToolTip("Jarvis")
        menu = QMenu()
        self._menu = menu  # a bandeja não é dona do menu
        self.show_action = menu.addAction("Mostrar o Jarvis", self.toggle_window)
        self.focus_action = menu.addAction("Só o robô", window.toggle_focus_mode)
        self.focus_action.setCheckable(True)
        self.mute_action = menu.addAction("Microfone mudo", self._toggle_mute)
        self.mute_action.setCheckable(True)
        menu.addSeparator()
        menu.addAction("Sair", self.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_activated)
        window.focus_mode_changed.connect(self.focus_action.setChecked)
        self.focus_action.setChecked(window.focus_mode)
        if voice is not None:
            voice.muted_changed.connect(self.mute_action.setChecked)
            self.mute_action.setChecked(voice.muted)
            self.mute_action.setEnabled(bool(getattr(getattr(voice, "config", None), "enabled", False)))
        else:
            self.mute_action.setEnabled(False)
        window.installEventFilter(self)

    def apply(self, enabled: bool, close_to_tray: bool) -> bool:
        """Liga/desliga o ícone. Devolve se ele está visível (sem bandeja no sistema, fica desligado e o fechar da janela é o normal)."""
        self._close_to_tray = bool(close_to_tray)
        self.tray.setVisible(bool(enabled) and self.available)
        return self.tray.isVisible()

    def toggle_window(self) -> None:
        w = self._window
        if w.isVisible() and not w.isMinimized():
            w.hide()
        else:
            w.show()
            w.setWindowState(w.windowState() & ~w.windowState().WindowMinimized)
            w.raise_()
            w.activateWindow()

    def quit(self) -> None:
        self._quitting = True
        self.tray.hide()
        QApplication.quit()

    def shutdown(self) -> None:
        self.tray.hide()

    def _toggle_mute(self) -> None:
        if self._voice is not None:
            self._voice.toggle_mute()

    def _on_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.toggle_window()

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt
        if obj is self._window and event.type() == QEvent.Type.Close and self._close_to_tray and self.tray.isVisible() and not self._quitting:
            event.ignore()
            self._window.hide()
            if not self._told:  # avisa uma vez por sessão que ele continua ativo
                self._told = True
                self.tray.showMessage("Jarvis", "Continua ouvindo na bandeja. Clique no ícone para abrir; “Sair” encerra.",
                                      QSystemTrayIcon.MessageIcon.Information, 4000)
            return True
        return False
