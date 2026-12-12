"""Configurações do Jarvis, geradas a partir do esquema validado (app/core/user_settings.py). Cada mudança do USUÁRIO é validada e
gravada na hora; repetir o mesmo valor não faz nada. Nenhum segredo é pedido ou mostrado aqui."""
from __future__ import annotations

from typing import Callable


from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QScrollArea, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from app.core.modes import MODES
from app.core.user_settings import SETTINGS, Setting
from app.services.audio_service import AudioError, list_input_devices
from app.services.metrics_service import PERIODS


def choice_label(key: str, choice: str) -> str:
    if key == "mode":
        return MODES[choice].label
    if key == "ui.avatar":
        return {"ROBOT_3D": "Robô 3D (girável)", "ROBOT_EYE": "Robô desenhado", "CLASSIC_ORB": "Orbe clássico"}[choice]
    if key == "ui.layout":
        return {"A": "A — robô com chat em gaveta", "E": "E — imersivo (só o robô)", "D": "D — mini flutuante"}[choice]
    if key == "ui.start_layout":
        return {"last": "O mesmo da última vez", "A": "A — robô com chat em gaveta", "E": "E — imersivo (só o robô)", "D": "D — mini flutuante"}[choice]
    return PERIODS.get(choice, choice) if key == "metrics.default_period" else choice


def device_label(name: str) -> str:
    """O Windows às vezes entrega "Headset (@System32\\drivers\\...;(HAYLOU S30))": mostra só "Headset (HAYLOU S30)"."""
    flat = " ".join(name.split())
    if "(@" in flat and ";(" in flat:
        return f"{flat.split('(@')[0].strip()} ({flat.rsplit(';(', 1)[1].rstrip(')')})"
    return flat


class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None, *, ai_configured: Callable[[], bool] = lambda: False, hotkey_status: Callable[[], str] = lambda: "", key_manager=None,
                 integrations=None, openers: dict[str, Callable[[], None]] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Configurações do Jarvis")
        self.resize(640, 700)
        self.settings, self._hotkey_status, self.integrations = settings, hotkey_status, integrations
        self.widgets: dict[str, QWidget] = {}
        outer = QVBoxLayout(self)
        self.tabs = QTabWidget()  # uma aba por categoria: nada foi removido, só reorganizado
        self._pages: dict[str, QVBoxLayout] = {}
        outer.addWidget(self.tabs)
        self.feedback = QLabel("")
        self.feedback.setWordWrap(True)
        outer.addWidget(self.feedback)
        sections: dict[str, QFormLayout] = {}
        for key, spec in SETTINGS.items():
            if spec.section not in sections:
                box = QGroupBox(spec.section)
                sections[spec.section] = QFormLayout(box)
                self._page(spec.section).addWidget(box)
            w = self._make(spec)
            self.widgets[key] = w
            label = spec.label + (" (vale ao reabrir)" if spec.restart else "")
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            h.addWidget(w, 1)
            sections[spec.section].addRow(label, row)
            if spec.help:
                note = QLabel(spec.help)
                note.setWordWrap(True)
                sections[spec.section].addRow("", note)
        self.mode_note = QLabel()
        self.mode_note.setWordWrap(True)
        sections["Assistente e IA"].addRow("", self.mode_note)
        self.key_label = QLabel("Chave da Anthropic: " + ("configurada (não é mostrada aqui)." if ai_configured() else
                                                         "NÃO configurada; sem ela só os comandos locais funcionam."))
        self.key_label.setWordWrap(True)
        sections["Assistente e IA"].addRow("", self.key_label)
        self.key_manager = key_manager
        if key_manager is not None:
            self._build_key_box(sections["Assistente e IA"])
        self.hotkey_label = QLabel(hotkey_status())
        self.hotkey_label.setWordWrap(True)
        sections["Atalho global"].addRow("Situação", self.hotkey_label)
        # resumo da manhã (a preferência já existe nas integrações da Etapa 8: uma só fonte)
        box = QGroupBox("Inicialização e resumo")
        v = QVBoxLayout(box)
        self.morning_auto, self.morning_speak = QCheckBox("Fazer o Resumo da Manhã ao abrir o Jarvis (uma vez por dia)"), QCheckBox("Falar o resumo")
        v.addWidget(self.morning_auto)
        v.addWidget(self.morning_speak)
        col = self._page("Painéis e resumo")
        self.morning_auto.clicked.connect(lambda _c=False: self._on_morning())
        self.morning_speak.clicked.connect(lambda _c=False: self._on_morning())
        col.addWidget(box)
        box = QGroupBox("Painéis")
        h = QHBoxLayout(box)
        for text, name in (("Rotinas…", "routines"), ("Métricas…", "metrics"), ("Agenda, e-mails, notícias e tempo…", "panels")):
            b = QPushButton(text)
            if openers and name in openers:
                b.clicked.connect(lambda _c=False, f=openers[name]: f())
            else:
                b.setEnabled(False)
            h.addWidget(b)
            setattr(self, f"{name}_button", b)
        col.addWidget(box)
        for page in self._pages.values():
            page.addStretch(1)
        self.reload()

    def _page(self, name: str) -> QVBoxLayout:
        if name not in self._pages:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            inner = QWidget()
            layout = QVBoxLayout(inner)
            scroll.setWidget(inner)
            self.tabs.addTab(scroll, name)
            self._pages[name] = layout
        return self._pages[name]

    def _build_key_box(self, form) -> None:
        """Campo da chave: mascarado, mostrar/ocultar, remover. Só valida o formato; nenhuma chamada à API."""
        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("sk-ant-…  (cole aqui e clique em Salvar chave)")
        self.key_show = QPushButton("Mostrar")
        self.key_show.setCheckable(True)
        self.key_show.toggled.connect(self._on_key_show)
        self.key_save, self.key_remove = QPushButton("Salvar chave"), QPushButton("Remover chave")
        self.key_save.clicked.connect(lambda _c=False: self._on_key_save())
        self.key_remove.clicked.connect(lambda _c=False: self._on_key_remove())
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        for w in (self.key_edit, self.key_show, self.key_save, self.key_remove):
            h.addWidget(w, 1 if w is self.key_edit else 0)
        form.addRow("Chave da Anthropic", row)
        self.key_status = QLabel()
        self.key_status.setWordWrap(True)
        form.addRow("", self.key_status)
        self._refresh_key_status()

    def _on_key_show(self, on: bool) -> None:
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password)
        self.key_show.setText("Ocultar" if on else "Mostrar")

    def _refresh_key_status(self, extra: str = "") -> None:
        source = self.key_manager.source()
        text = {"app": "Chave guardada neste app, protegida para o seu usuário do Windows (não fica em texto no disco).",
                "ambiente": "Usando a chave da variável de ambiente/.env. Salvar uma chave aqui passa a ter prioridade sobre ela.",
                "": "Nenhuma chave configurada."}[source]
        mode = "" if self.settings.value("mode") != "LOCAL" else " O modo atual é LOCAL: a chave só é usada fora dele (a troca de modo é sua decisão)."
        self.key_remove.setEnabled(source == "app")
        self.key_status.setText((extra + " " if extra else "") + text + mode)

    def _on_key_save(self) -> None:
        error = self.key_manager.save(self.key_edit.text())
        if not error:
            self.key_edit.clear()
            self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.key_show.setChecked(False)
        self._refresh_key_status(error or "Chave salva (formato conferido; não foi feita nenhuma chamada à API).")

    def _on_key_remove(self) -> None:
        self.key_manager.clear()
        self._refresh_key_status("Chave removida deste app.")

    # --- construção ---
    def _make(self, spec: Setting) -> QWidget:
        k = spec.key
        if spec.kind == "device":
            w = QComboBox()
            w.addItem("Padrão do sistema", "")
            try:
                names = [d.name for d in list_input_devices()]
            except AudioError:
                names = []
            for name in dict.fromkeys(names):
                w.addItem(device_label(name), name)
            w.activated.connect(lambda _i=0, key=k: self._on_user(key))
        elif spec.kind == "choice":
            w = QComboBox()
            for c in spec.choices:
                w.addItem(choice_label(k, c), c)
            w.activated.connect(lambda _i=0, key=k: self._on_user(key))
        elif spec.kind == "bool":
            w = QCheckBox()
            w.clicked.connect(lambda _c=False, key=k: self._on_user(key))
        elif spec.kind == "int":
            w = QSpinBox()
            w.setRange(int(spec.low), int(spec.high))
            w.editingFinished.connect(lambda key=k: self._on_user(key))
        elif spec.kind == "float":
            w = QDoubleSpinBox()
            w.setRange(spec.low, spec.high)
            w.setDecimals(2)
            w.setSingleStep(0.05)
            w.editingFinished.connect(lambda key=k: self._on_user(key))
        else:
            w = QLineEdit()
            w.editingFinished.connect(lambda key=k: self._on_user(key))
        w.setAccessibleName(spec.label)
        return w

    # --- valores ---
    def _load_one(self, key: str) -> None:
        spec, w, value = SETTINGS[key], self.widgets[key], self.settings.value(key)
        if spec.kind == "device":
            value = value or ""
            if w.findData(value) < 0:
                w.addItem(f"{' '.join(str(value).split())} (não conectado)", value)
            w.setCurrentIndex(w.findData(value))
        elif spec.kind == "choice":
            if w.findData(value) < 0:
                w.addItem(f"{value} (personalizado)", value)
            w.setCurrentIndex(w.findData(value))
        elif spec.kind == "bool":
            w.setChecked(bool(value))
        elif spec.kind in ("int", "float"):
            w.setValue(value)
        else:
            w.setText(str(value))
        if key == "mode":
            self.mode_note.setText(MODES[value].description)

    def reload(self) -> None:
        for key in SETTINGS:
            self._load_one(key)
        if self.integrations is not None:
            cfg = self.integrations.config
            self.morning_auto.setChecked(cfg.morning_auto)
            self.morning_speak.setChecked(cfg.morning_speak)
        else:
            self.morning_auto.setEnabled(False)
            self.morning_speak.setEnabled(False)
        self.hotkey_label.setText(self._hotkey_status())

    def _read(self, key: str):
        spec, w = SETTINGS[key], self.widgets[key]
        return (w.currentData() if spec.kind in ("choice", "device") else w.isChecked() if spec.kind == "bool" else w.value() if spec.kind in ("int", "float") else w.text())

    def _on_user(self, key: str) -> None:
        r = self.settings.set(key, self._read(key))
        self.feedback.setText(("✔ " if r.ok else "✖ ") + r.message)
        if not r.ok or key == "mode":
            self._load_one(key)  # recusou: volta ao valor válido; modo: atualiza a explicação
        self.hotkey_label.setText(self._hotkey_status())

    def _on_morning(self) -> None:
        if self.integrations is None:
            return
        cfg = self.integrations.config
        ok, msg = self.integrations.set_morning(self.morning_auto.isChecked(), self.morning_speak.isChecked(), cfg.morning_ai_polish)
        self.feedback.setText(("✔ " if ok else "✖ ") + msg)
