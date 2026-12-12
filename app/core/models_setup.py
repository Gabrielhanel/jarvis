"""Modelos de voz: achar uma pasta que os tenha e copiá-los para a pasta do Jarvis. Só copia arquivos locais; nunca baixa nada."""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Callable

STT_DIR = "faster-whisper-medium"
KOKORO_FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")


def find_models(folder: str | Path) -> dict[str, Path] | None:
    """A pasta (a que contém faster-whisper-medium e kokoro) é válida se tiver tudo o que o app precisa; senão None."""
    root = Path(folder)
    found = {"stt": root / STT_DIR, "model": root / "kokoro" / KOKORO_FILES[0], "voices": root / "kokoro" / KOKORO_FILES[1]}
    ok = (found["stt"] / "model.bin").is_file() and found["model"].is_file() and found["voices"].is_file()
    return found if ok else None


def candidate_dirs(program_dir: Path | None = None) -> list[Path]:
    """Lugares comuns onde os modelos podem estar (instalação antiga, pasta nova do Jarvis, ao lado do instalador)."""
    home = Path(os.environ.get("USERPROFILE", Path.home()))
    out = [home / "Downloads" / "Jarvis" / "assets" / "models", home / "Downloads" / "jarvis_python_etapa8" / "jarvis" / "assets" / "models",
           home / "Documents" / "Jarvis" / "assets" / "models"]
    if program_dir:
        out.insert(0, program_dir / "assets" / "models")
    return [p for p in out if find_models(p)]


def needed_files(root: Path) -> list[Path]:
    """Só o necessário: todos os arquivos do modelo de reconhecimento e os dois arquivos da voz."""
    files = [p for p in (root / STT_DIR).rglob("*") if p.is_file() and ".cache" not in p.relative_to(root).parts]  # .cache é só metadado de download
    return files + [root / "kokoro" / name for name in KOKORO_FILES]


def total_size(root: Path) -> int:
    return sum(p.stat().st_size for p in needed_files(root))


def copy_models(src: Path, dst: Path, progress: Callable[[int, int], None] | None = None, cancelled: Callable[[], bool] = lambda: False) -> int:
    """Copia para dst (cria as pastas). Pula arquivo que já existe com o mesmo tamanho. Devolve os bytes copiados; None-safe com cancelamento."""
    files = needed_files(src)
    total, done, copied = sum(p.stat().st_size for p in files), 0, 0
    for path in files:
        target = dst / path.relative_to(src)
        size = path.stat().st_size
        if target.is_file() and target.stat().st_size == size:
            done += size
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            part = target.with_suffix(target.suffix + ".parte")
            with path.open("rb") as fin, part.open("wb") as fout:
                while chunk := fin.read(1 << 20):
                    if cancelled():
                        fout.close()
                        part.unlink(missing_ok=True)
                        return copied
                    fout.write(chunk)
                    done, copied = done + len(chunk), copied + len(chunk)
                    if progress:
                        progress(done, total)
            part.replace(target)
        if progress:
            progress(done, total)
    return copied


def free_space(path: Path) -> int:
    probe = path
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    return shutil.disk_usage(probe).free
