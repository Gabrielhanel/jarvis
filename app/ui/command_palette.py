"""Paleta de comandos (Ctrl+K): digite parte do nome e Enter. Só chama ações que já existem na interface."""
from __future__ import annotations

import unicodedata
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout


def _plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


class CommandPalette(QDialog):
    def __init__(self, parent, actions: list[tuple[str, Callable[[], None]]]) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._actions = actions
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Digite um comando…  (Esc fecha)")
        self.list = QListWidget()
        lay.addWidget(self.edit)
        lay.addWidget(self.list)
        self.edit.textChanged.connect(self._filter)
        self.edit.returnPressed.connect(self.run_current)
        self.list.itemActivated.connect(lambda _i: self.run_current())
        self._filter("")

    def _filter(self, text: str) -> None:
        words = _plain(text).split()
        self.list.clear()
        for i, (label, _fn) in enumerate(self._actions):
            if all(w in _plain(label) for w in words):
                item = QListWidgetItem(label)
                item.setData(Qt.ItemDataRole.UserRole, i)
                self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)
        self.list.setFixedHeight(min(320, 26 * max(1, self.list.count()) + 6))
        self.adjustSize()

    def run_current(self) -> None:
        item = self.list.currentItem()
        if item is None:
            return
        fn = self._actions[item.data(Qt.ItemDataRole.UserRole)][1]
        self.accept()
        fn()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            step = 1 if event.key() == Qt.Key.Key_Down else -1
            self.list.setCurrentRow(max(0, min(self.list.count() - 1, self.list.currentRow() + step)))
            return
        super().keyPressEvent(event)
