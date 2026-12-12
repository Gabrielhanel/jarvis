"""Jarvis desktop (Python + PySide6 + SQLite)."""
import sys
from pathlib import Path


def _read_version() -> str:
    """A versão vem do arquivo VERSION (uma só fonte: app, PyInstaller e instalador). Empacotado, ele fica ao lado dos módulos."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    try:
        return (base / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


__version__ = _read_version()
