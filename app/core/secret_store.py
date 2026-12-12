"""Guarda a chave de API protegida para o usuário do Windows (DPAPI, via ctypes: sem dependência nova).
O arquivo só pode ser aberto por esta conta no mesmo computador. Fora do Windows o armazenamento fica indisponível (use o .env)."""
from __future__ import annotations

import base64
import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

KEY_PREFIX = "sk-ant-"
_ENTROPY = b"Jarvis.AnthropicKey.v1"


class SecretError(Exception):
    """Mensagens nunca incluem o valor da chave."""


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def available() -> bool:
    return sys.platform == "win32"


def validate_format(key: str) -> str:
    """Só o formato (nenhuma chamada de rede). Devolve a chave limpa ou levanta SecretError."""
    key = (key or "").strip().strip("\"'")
    if not key.startswith(KEY_PREFIX):
        raise SecretError(f"A chave da Anthropic começa com “{KEY_PREFIX}”. Confira se copiou a chave inteira.")
    if len(key) < 30 or any(c.isspace() for c in key):
        raise SecretError("A chave parece incompleta ou tem espaços. Copie de novo, sem espaços.")
    return key


def _blob(data: bytes):
    buf = ctypes.create_string_buffer(data, len(data))
    return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def _call(fn_name: str, data: bytes) -> bytes:
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    src, keep1 = _blob(data)
    ent, keep2 = _blob(_ENTROPY)
    out = _Blob()
    fn = getattr(crypt32, fn_name)
    ok = fn(ctypes.byref(src), None, ctypes.byref(ent), None, None, 0, ctypes.byref(out)) if fn_name == "CryptProtectData" else \
        fn(ctypes.byref(src), None, ctypes.byref(ent), None, None, 0, ctypes.byref(out))
    if not ok:
        raise SecretError("O Windows não conseguiu proteger/abrir a chave guardada.")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel32.LocalFree(out.pbData)


def protect(data: bytes) -> bytes:
    return _call("CryptProtectData", data)


def unprotect(data: bytes) -> bytes:
    return _call("CryptUnprotectData", data)


def save(path: Path, key: str) -> None:
    if not available():
        raise SecretError("Guardar a chave só funciona no Windows. Use a variável ANTHROPIC_API_KEY ou o .env.")
    key = validate_format(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(base64.b64encode(protect(key.encode("utf-8"))).decode("ascii"), encoding="ascii")
    tmp.replace(path)


def load(path: Path) -> str | None:
    if not available() or not path.is_file():
        return None
    try:
        return unprotect(base64.b64decode(path.read_text(encoding="ascii").strip())).decode("utf-8") or None
    except (SecretError, ValueError, OSError):
        return None  # arquivo de outra conta/computador ou corrompido: o app cai para o .env


def clear(path: Path) -> bool:
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False
