"""Janela principal: só compõe os componentes e repassa sinais. Sem regra de negócio."""
from __future__ import annotations

import uuid

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QBoxLayout, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget

from app import __version__
from app.core.config import Config
from app.core.modes import profile as _mode_profile
from app.ui.command_palette import CommandPalette
from app.ui.components.mini_bar import MiniBar
from app.ui.conversations_panel import ConversationsPanel
from app.ui.toast import Toast
from app.ui.components import AvatarView, ChatView, ConfirmationBar, Header, InputBar, MessageRole, StatusBar
from app.ui.states import JarvisState
from app.ui.styles.theme import SPACING, build_stylesheet


class MainWindow(QMainWindow):
    message_submitted = Signal(str, str, str)  # (id, texto, origem: "texto" | "voz")
    retry_requested = Signal()
    action_confirmed = Signal(str)  # (id da confirmação)
    action_cancelled = Signal(str)
    action_expired = Signal(str)
    microphone_clicked = Signal()
    mute_clicked = Signal()
    settings_clicked = Signal()
    voice_test_clicked = Signal()
    panels_requested = Signal()
    morning_requested = Signal()
    stop_speech_clicked = Signal()
    state_changed = Signal(object)  # JarvisState
    drawer_changed = Signal(bool)
    models_choose_requested = Signal()
    models_copy_requested = Signal()
    focus_mode_changed = Signal(bool)  # modo só o robô ligado/desligado (a janela é a fonte única do estado)

    ui_mode_changed = Signal(str)  # "A" (robô + chat em gaveta), "E" (imersivo: só o robô) ou "D" (mini flutuante)

    WIDE_BREAKPOINT = 1100  # a partir daqui, o robô e a gaveta do chat ficam lado a lado

    def __init__(self, config: Config) -> None:
        super().__init__()
        self.setWindowTitle("Jarvis")
        self.resize(980, 740)
        self.setMinimumSize(560, 520)
        self.setStyleSheet(build_stylesheet(config.get("ui.accent")))
        self._state = JarvisState.IDLE
        self.ai_busy = False  # a IA está processando: a ponte de voz não sobrescreve o orb
        self._seen_ids: dict[str, None] = {}
        self._wide = False
        self._focus, self._sidebar_wanted, self._unread = False, True, 0
        self._mode, self._return_mode, self._drawer_wanted = "A", "A", True
        self._normal_geometry = None
        self._fs_from_e = False  # a tela cheia foi ligada pelo modo E (e some junto com ele)
        self._mic_muted, self._pulse_on = False, True

        self.current_conversation_id: str | None = None  # a conversa que está NA TELA (a ponte só mostra respostas dela)
        self.header = Header("JARVIS", self._subtitle(config.get("mode"), config.ai_config().model))  # modelo EFETIVO (o enviado à API)
        self.sidebar = ConversationsPanel()
        self.orb = AvatarView(config.get("ui.avatar", "ROBOT_3D"))  # valor inválido = padrão; sem 3D cai no robô desenhado
        self.orb.set_idle_timings(config.get("ui.idle_dim_s", 120), config.get("ui.idle_sleep_s", 300))
        self.message_submitted.connect(lambda *_: self.orb.notify_activity())  # mensagem digitada/falada = atividade (acorda o robô)
        self.chat = ChatView()
        self.input_bar = InputBar()
        self.confirm_bar = ConfirmationBar()
        self.status_bar = StatusBar()
        self.status_bar.set_info(f"v{__version__}")

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(SPACING["lg"] + 6, SPACING["lg"], SPACING["lg"] + 6, SPACING["md"])
        outer.setSpacing(SPACING["md"])
        self._drawer = QWidget()  # a gaveta: lista de conversas + chat; abre e fecha
        self._drawer.setObjectName("drawer")
        drawer_row = QHBoxLayout(self._drawer)
        drawer_row.setContentsMargins(0, 0, 0, 0)
        drawer_row.setSpacing(SPACING["md"])
        drawer_row.addWidget(self.sidebar)
        drawer_row.addWidget(self.chat, 1)
        self.chat.setMinimumWidth(300)
        self._bottom = QWidget()  # confirmação e caixa de digitação ficam sempre ao alcance (menos no mini)
        bottom_col = QVBoxLayout(self._bottom)
        bottom_col.setContentsMargins(0, 0, 0, 0)
        bottom_col.setSpacing(SPACING["sm"])
        bottom_col.addWidget(self.confirm_bar)
        bottom_col.addWidget(self.input_bar)
        self.caption = QLabel()  # nos modos E e D: a última resposta ou aviso, por pouco tempo
        self.caption.setObjectName("caption")
        self.caption.setWordWrap(True)
        self.caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption.setAccessibleName("Última mensagem do Jarvis")
        self.caption.hide()
        self._caption_timer = QTimer(self)
        self._caption_timer.setSingleShot(True)
        self._caption_timer.timeout.connect(self.caption.hide)
        self.state_pill = QLabel()  # indicador grande sob o robô: Pronto, Ouvindo, Pensando, Falando, Erro, Mudo
        self.state_pill.setObjectName("statePill")
        self.state_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.state_pill.setAccessibleName("Estado do Jarvis")
        self._pulse = QTimer(self)
        self._pulse.setInterval(550)
        self._pulse.timeout.connect(self._on_pulse)
        self.mini = MiniBar()
        self.mini.hide()
        orb_column = QVBoxLayout()
        orb_column.setSpacing(SPACING["sm"])
        orb_column.addWidget(self.orb, 1)
        orb_column.addWidget(self.state_pill, 0, Qt.AlignmentFlag.AlignHCenter)
        orb_column.addWidget(self.caption)
        orb_column.addWidget(self.mini)
        self._outer = outer
        outer.addWidget(self.header)
        self._content = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self._content.setSpacing(SPACING["lg"])
        self._content.addLayout(orb_column, 1)
        self._content.addWidget(self._drawer)
        outer.addLayout(self._content, 1)
        outer.addWidget(self._bottom)
        outer.addWidget(self.status_bar)
        self.toast = Toast(root)
        self.models_notice = QFrame()  # aparece quando falta o modelo de voz; digitar continua possível
        self.models_notice.setObjectName("modelsNotice")
        notice_row = QHBoxLayout(self.models_notice)
        self.models_notice_text = QLabel()
        self.models_notice_text.setWordWrap(True)
        notice_row.addWidget(self.models_notice_text, 1)
        self.models_choose_button = QPushButton("Escolher pasta dos modelos")
        self.models_copy_button = QPushButton("Copiar para a pasta do Jarvis")
        dismiss = QPushButton("Depois")
        for b in (self.models_choose_button, self.models_copy_button, dismiss):
            notice_row.addWidget(b)
        self.models_choose_button.clicked.connect(self.models_choose_requested)
        self.models_copy_button.clicked.connect(self.models_copy_requested)
        dismiss.clicked.connect(self.hide_models_notice)
        self.models_notice.hide()
        outer.insertWidget(1, self.models_notice)
        self._apply_layout()

        self.input_bar.message_submitted.connect(lambda sid, text: self._on_message_submitted(sid, text, "texto"))
        self.input_bar.retry_clicked.connect(self.retry_requested)
        self.confirm_bar.confirmed.connect(self.action_confirmed)
        self.confirm_bar.cancelled.connect(self.action_cancelled)
        self.confirm_bar.expired.connect(self.action_expired)
        self.input_bar.microphone_clicked.connect(self.microphone_clicked)
        self.input_bar.mute_clicked.connect(self.mute_clicked)
        self.header.settings_clicked.connect(self.settings_clicked)
        self.header.conversations_clicked.connect(self.toggle_sidebar)
        self.header.voice_test_clicked.connect(self.voice_test_clicked)
        self.header.panels_clicked.connect(self.panels_requested)
        self.header.morning_clicked.connect(self.morning_requested)
        self.header.stop_speech_clicked.connect(self.stop_speech_clicked)
        self.header.focus_clicked.connect(self.toggle_focus_mode)
        self.header.chat_clicked.connect(self.toggle_drawer)
        self.header.mini_clicked.connect(lambda: self.set_ui_mode("A" if self._mode == "D" else "D"))
        self.mini.mic_button.clicked.connect(self.microphone_clicked)
        self.mini.mute_button.clicked.connect(lambda _c=False: self.mute_clicked.emit())
        self.mini.stop_button.clicked.connect(self.stop_speech_clicked)
        self.mini.expand_button.clicked.connect(lambda _c=False: self.set_ui_mode("A"))
        self.mini.close_button.clicked.connect(self.close)
        self._refresh_pill()
        QShortcut(QKeySequence("Ctrl+Alt+H"), self, activated=self.toggle_focus_mode).setContext(Qt.ShortcutContext.ApplicationShortcut)
        for key, mode in ("Ctrl+1", "A"), ("Ctrl+2", "E"), ("Ctrl+3", "D"):
            QShortcut(QKeySequence(key), self, activated=lambda m=mode: self.set_ui_mode(m))
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self.open_palette)
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_fullscreen).setContext(Qt.ShortcutContext.ApplicationShortcut)
        self.input_bar.focus_input()

    # --- API pública: é por aqui que os serviços futuros falam com a UI ---
    @property
    def state(self) -> JarvisState:
        return self._state

    def set_state(self, state: JarvisState | str) -> None:
        state = JarvisState.coerce(state)
        if state is self._state:
            return
        self._state = state
        self.orb.set_state(state)
        self.header.set_state(state)
        self.status_bar.set_state(state)
        self._refresh_pill()
        self.state_changed.emit(state)

    def set_mic_muted(self, muted: bool) -> None:
        self._mic_muted = bool(muted)
        self.mini.set_muted(self._mic_muted)
        self._refresh_pill()

    def _refresh_pill(self) -> None:
        from app.ui.styles.theme import STATE_COLORS
        muted = self._mic_muted and self._state is JarvisState.IDLE
        color = "#f87171" if muted else STATE_COLORS[self._state]
        active = self._state in (JarvisState.LISTENING, JarvisState.THINKING, JarvisState.SPEAKING)
        dot = "●" if (self._pulse_on or not active) else "○"
        self.state_pill.setText(f"{dot}  {'Microfone mudo' if muted else self._state.label}")
        self.state_pill.setStyleSheet(f"color: {color}; border-color: {color};")
        if active and not self._pulse.isActive():
            self._pulse.start()
        elif not active:
            self._pulse.stop()
            self._pulse_on = True

    def _on_pulse(self) -> None:
        self._pulse_on = not self._pulse_on
        self._refresh_pill()

    def add_message(self, role: MessageRole, text: str) -> None:
        self.chat.add_message(role, text)
        if self._mode in ("E", "D") and role is not MessageRole.USER:
            if self._mode == "E":
                self._unread += 1
                self.header.set_focus_mode(True, self._unread)
            self._show_caption(role, text)
        elif role is MessageRole.SYSTEM:
            self.toast.show_message(text)  # avisos do sistema aparecem e somem; o registro continua no chat

    # --- modo só o robô ---
    @property
    def focus_mode(self) -> bool:
        return self._focus

    def toggle_focus_mode(self) -> None:
        self.set_focus_mode(not self._focus)

    def set_focus_mode(self, focus: bool) -> None:
        """Compatível com o antigo "só o robô": ligar = modo E; desligar volta ao modo anterior (A ou D)."""
        if bool(focus) == (self._mode == "E"):
            return
        self.set_ui_mode("E" if focus else (self._return_mode if self._return_mode != "E" else "A"))

    @property
    def ui_mode(self) -> str:
        return self._mode

    def set_ui_mode(self, mode: str) -> None:
        mode = mode if mode in ("A", "E", "D") else "A"
        if mode == self._mode:
            return
        old, was_focus = self._mode, self._mode == "E"
        if mode == "D" and self.is_fullscreen:
            self.set_fullscreen(False)
        if old != "E" and mode == "E":
            self._return_mode = old
        elif mode != "E":
            self._return_mode = mode
        self._mode, self._focus, self._unread = mode, mode == "E", 0
        if mode == "D" and old != "D":
            self._normal_geometry = self.geometry()
            self._set_mini_window(True)
        elif old == "D" and mode != "D":
            self._set_mini_window(False)
        self.header.setVisible(mode != "D")
        self._drawer.setVisible(mode == "A" and self._drawer_wanted)
        self.sidebar.setVisible(self._sidebar_wanted)
        self._bottom.setVisible(mode != "D")
        self.status_bar.setVisible(mode != "D")
        self.mini.setVisible(mode == "D")
        self.input_bar.set_compact(mode == "E")
        self.header.set_focus_mode(mode == "E")
        self._outer.setContentsMargins(*((8, 8, 8, 8) if mode == "D" else (SPACING["lg"] + 6, SPACING["lg"], SPACING["lg"] + 6, SPACING["md"])))
        self.caption.hide()
        self._caption_timer.stop()
        self._apply_layout()
        if mode == "A":
            self.input_bar.focus_input()
        if mode == "E" and not self.is_fullscreen:
            self._fs_from_e = True
            self.set_fullscreen(True)
        elif old == "E" and mode != "E" and self._fs_from_e:
            self.set_fullscreen(False)
        self.ui_mode_changed.emit(mode)
        if (mode == "E") != was_focus:
            self.focus_mode_changed.emit(mode == "E")

    # --- tela cheia de verdade (sem barra de título nem barra de tarefas) ---
    @property
    def is_fullscreen(self) -> bool:
        return bool(self.windowState() & Qt.WindowState.WindowFullScreen)

    def set_fullscreen(self, on: bool) -> None:
        on = bool(on)
        if on == self.is_fullscreen:
            return
        if on and self._mode == "D":
            self.set_ui_mode("A")  # o mini não tem tela cheia
        if not on:
            self._fs_from_e = False
        state = self.windowState()
        self.setWindowState(state | Qt.WindowState.WindowFullScreen if on else state & ~Qt.WindowState.WindowFullScreen)

    def toggle_fullscreen(self) -> None:
        self._fs_from_e = False  # F11 manual: não acompanha mais o modo E
        self.set_fullscreen(not self.is_fullscreen)

    def _set_mini_window(self, mini: bool) -> None:
        """O mini é a mesma janela, sem moldura e sempre por cima (arraste pela margem); sair restaura o tamanho e a posição."""
        visible = self.isVisible()
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
        if mini:
            self.setMinimumSize(300, 340)
            self.setWindowFlags(self.windowFlags() | flags)
            self.resize(340, 440)
        else:
            self.setWindowFlags(self.windowFlags() & ~flags)
            self.setMinimumSize(560, 520)
            if self._normal_geometry is not None:
                self.setGeometry(self._normal_geometry)
        if visible:
            self.show()

    def toggle_drawer(self) -> None:
        self.set_drawer_open(not self._drawer_wanted)

    def set_drawer_open(self, opened: bool) -> None:
        self._drawer_wanted = bool(opened)
        self._drawer.setVisible(self._mode == "A" and self._drawer_wanted)
        self.drawer_changed.emit(self._drawer_wanted)

    @property
    def drawer_open(self) -> bool:
        return self._drawer_wanted

    def open_models_folder(self) -> None:
        """Só abre (e cria, se faltar) a pasta onde o app procura os modelos de voz; não baixa nem copia nada."""
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from app.core.config import MODELS_DIR
        try:
            MODELS_DIR.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(MODELS_DIR)))

    def open_palette(self) -> None:
        """Ctrl+K: lista pesquisável com as mesmas ações dos botões e atalhos."""
        actions = [("Falar com o Jarvis (microfone)", self.microphone_clicked.emit), ("Silenciar ou ligar o microfone", self.mute_clicked.emit),
                   ("Parar a fala", self.stop_speech_clicked.emit), ("Testar a voz", self.voice_test_clicked.emit),
                   ("Abrir configurações", self.settings_clicked.emit), ("Resumo da manhã", self.morning_requested.emit),
                   ("Abrir painéis (agenda, e-mails, notícias, tempo)", self.panels_requested.emit),
                   ("Abrir a pasta dos modelos de voz", self.open_models_folder),
                   ("Mostrar ou esconder o chat", self.toggle_drawer), ("Mostrar ou esconder a lista de conversas", self.toggle_sidebar),
                   ("Tela cheia (F11)", self.toggle_fullscreen), ("Modo A: robô com chat ao lado", lambda: self.set_ui_mode("A")), ("Modo E: imersivo, só o robô", lambda: self.set_ui_mode("E")),
                   ("Modo D: mini janela flutuante", lambda: self.set_ui_mode("D"))]
        self._palette = CommandPalette(self, actions)
        self._palette.adjustSize()
        self._palette.move(self.mapToGlobal(QPoint(max(0, self.width() // 2 - self._palette.width() // 2), 90)))
        self._palette.show()
        self._palette.edit.setFocus()

    def _show_caption(self, role: MessageRole, text: str) -> None:
        text = " ".join(text.split())
        text = text if len(text) <= 220 else text[:217].rstrip() + "…"
        self.caption.setText(("Aviso: " if role is MessageRole.SYSTEM else "") + text)
        self.caption.show()
        self._caption_timer.start(max(5000, min(15000, 60 * len(text))))  # tempo de leitura, entre 5 e 15 s

    def submit_text(self, text: str, submission_id: str | None = None, source: str = "voz") -> None:
        """Entrada de texto vinda de fora da caixa de digitação (ex.: voz): mesmo caminho do Enter."""
        self._on_message_submitted(submission_id or uuid.uuid4().hex, text, source)

    def show_retry(self, visible: bool) -> None:
        self.input_bar.show_retry(visible)

    @staticmethod
    def _subtitle(mode, model: str) -> str:
        return f"modo {_mode_profile(mode).label.lower()} · modelo {model}"

    def set_header_info(self, mode, model: str) -> None:
        self.header.set_subtitle(self._subtitle(mode, model))

    def toggle_sidebar(self) -> None:
        self.set_sidebar_visible(not self._sidebar_wanted)

    def set_sidebar_visible(self, visible: bool) -> None:
        self._sidebar_wanted = bool(visible)  # a lista fica dentro da gaveta: escondida com ela, mas a escolha é lembrada
        self.sidebar.setVisible(self._sidebar_wanted)

    def reset_chat(self) -> None:
        """Esvazia SÓ o que está na tela (as conversas continuam no banco) para carregar outra conversa sem duplicar mensagens."""
        self.chat.clear()
        self._history_restored = False

    def show_models_notice(self, kind: str = "voz") -> None:
        self.models_notice_text.setText(
            "Faltam os modelos de voz (não vêm no instalador). Você pode escolher a pasta onde eles estão, ou copiá-los para a pasta do Jarvis. "
            "Enquanto isso, o Jarvis continua funcionando por texto.")
        self.models_notice.setVisible(self._mode != "D")

    def hide_models_notice(self) -> None:
        self.models_notice.hide()

    def show_confirmation(self, pending_id: str, summary: str, ttl_s: float) -> None:
        self.confirm_bar.show_request(pending_id, summary, ttl_s)

    def hide_confirmation(self, pending_id: str | None = None) -> None:
        self.confirm_bar.clear(pending_id)

    def set_status_message(self, text: str) -> None:
        self.status_bar.set_message(text)

    # --- interno ---
    def _on_message_submitted(self, submission_id: str, text: str, source: str) -> None:
        text = text.strip()
        if not text or submission_id in self._seen_ids:  # mesmo evento entregue duas vezes: ignorado
            return
        self._seen_ids[submission_id] = None
        if len(self._seen_ids) > 256:
            self._seen_ids.pop(next(iter(self._seen_ids)))
        self.add_message(MessageRole.USER, text)  # a mensagem do usuário entra na conversa uma única vez
        self.message_submitted.emit(submission_id, text, source)

    def _apply_layout(self) -> None:
        self._content.setDirection(QBoxLayout.Direction.LeftToRight if self._wide else QBoxLayout.Direction.TopToBottom)
        self._content.setStretch(0, 5 if self._wide else 3)
        self._content.setStretch(1, 4 if self._wide else 4)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if self._mode == "D" and event.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()  # o mini não tem moldura: arrasta-se por qualquer área livre
            return
        super().mousePressEvent(event)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        wide = self.width() >= self.WIDE_BREAKPOINT
        if wide != self._wide:
            self._wide = wide
            self._apply_layout()
        if self.toast.isVisible():
            self.toast.reposition()
