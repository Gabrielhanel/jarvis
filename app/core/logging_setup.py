"""Log em arquivo (com rotação) e captura de erros não tratados, sem gravar dados privados.

O console continua como sempre. O ARQUIVO é filtrado por lista de permissão, porque é ele que fica no disco e que
alguém pode anexar a um pedido de ajuda:

- do Jarvis: o modelo da mensagem, números e identificadores curtos; texto livre vira <omitido>;
- exceções: tipo e pilha (arquivo, linha, função), nunca a mensagem nem a linha de código;
- bibliotecas de terceiros: só nível, origem e posição, nunca o texto (pode conter URL privada ou credencial).

Valores que NUNCA devem ir para o arquivo, mesmo parecendo identificadores, são marcados com `Private(...)`.
"""
from __future__ import annotations

import faulthandler
import logging
import logging.handlers
import re
import sys
import threading
import traceback
from enum import Enum
from pathlib import Path

MAX_BYTES, BACKUPS = 1_000_000, 3
OMITTED = "<omitido>"
_SAFE_TOKEN = re.compile(r"[\w.\-]{1,32}")
_SECRETS = (re.compile(r"sk-[A-Za-z0-9_\-]{6,}"), re.compile(r"[\w.+\-]+@[\w\-]+\.[\w.\-]+"), re.compile(r"[a-z][a-z0-9+.\-]*://\S+", re.I))

log = logging.getLogger("jarvis")


class Private(str):
    """Texto do usuário: aparece no console como antes e nunca é escrito no arquivo de log."""


def _clean(value):
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, BaseException):
        return f"<{type(value).__name__}>"
    if isinstance(value, Private):
        return OMITTED
    if isinstance(value, Enum):
        return value.name
    text = str(value)
    return text if _SAFE_TOKEN.fullmatch(text) and not text.startswith("sk-") else OMITTED


def _scrub(text: str) -> str:
    home = str(Path.home())
    text = text.replace(home, "~").replace(home.replace("\\", "/"), "~")
    for pattern in _SECRETS:
        text = pattern.sub(OMITTED, text)
    return text


def _stack(exc_info) -> str:
    kind, _value, tb = exc_info
    frames = [f"    {Path(f.filename).name}:{f.lineno} em {f.name}" for f in traceback.extract_tb(tb)]
    return "\n".join([f"  {getattr(kind, '__name__', 'Exception')}"] + frames)


class PrivacyFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:  # não altera o registro: o console recebe o original
        ours = record.name == "jarvis" or record.name.startswith("jarvis.")
        if ours:
            template, args = str(record.msg), record.args
            try:
                if isinstance(args, dict):
                    message = template % {k: _clean(v) for k, v in args.items()}
                else:
                    message = template % tuple(_clean(a) for a in args) if args else template
            except (TypeError, ValueError, KeyError):
                message = template
        else:
            message = f"mensagem de biblioteca omitida ({record.module}.py:{record.lineno})"
        line = f"{self.formatTime(record)} {record.levelname} {record.name} {_scrub(message)}"
        if record.exc_info and record.exc_info[0] is not None:
            line += "\n" + _stack(record.exc_info)
        return line


def _install_hooks() -> None:
    def hook(kind, value, tb):
        if issubclass(kind, KeyboardInterrupt):
            sys.__excepthook__(kind, value, tb)
            return
        log.critical("[APP] erro não tratado", exc_info=(kind, value, tb))

    def thread_hook(args):
        if args.exc_type is not SystemExit:
            log.critical("[APP] erro não tratado em uma thread", exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    sys.excepthook = hook  # o PySide6 também usa este gancho para erros dentro de slots
    threading.excepthook = thread_hook


def setup_logging(log_dir: Path, *, console: bool = True) -> Path | None:
    """Prepara console + arquivo rotativo + captura global. Devolve o arquivo, ou None se não deu para criá-lo."""
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in list(root.handlers):
        if getattr(handler, "_jarvis", False):
            root.removeHandler(handler)
            handler.close()
    handlers: list[logging.Handler] = []
    if console and sys.stderr is not None:  # pythonw não tem console
        stream = logging.StreamHandler()
        stream.setFormatter(logging.Formatter("%(message)s"))
        handlers.append(stream)
    path: Path | None = Path(log_dir) / "jarvis.log"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(path, maxBytes=MAX_BYTES, backupCount=BACKUPS, encoding="utf-8")
        file_handler.setFormatter(PrivacyFormatter())
        handlers.append(file_handler)
    except OSError as exc:
        path, failure = None, type(exc).__name__
    for handler in handlers:
        handler._jarvis = True
        root.addHandler(handler)
    _install_hooks()
    if path is None:
        log.warning("[APP] sem log em arquivo (%s)", failure)
    else:
        try:  # falhas nativas (CTranslate2, ONNX, PortAudio) não passam pelo Python: o faulthandler grava só a pilha
            crash = open(path.parent / "falhas_nativas.log", "a", encoding="utf-8")  # noqa: SIM115 - fica aberto até sair
            faulthandler.enable(file=crash)
        except OSError:
            pass
    return path
