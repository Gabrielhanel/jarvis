"""Fecha uma versão: confere que nada pessoal entrou no pacote, copia o instalador para releases\\<versão>\\, grava o SHA256 e a nota.
Rodar a partir de codigo\\ (o build.cmd faz isso). Só lê arquivos; nunca imprime o conteúdo de nenhum arquivo do usuário."""
import hashlib
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
PROGRAM, SETUP = ROOT / "dist" / "Jarvis", ROOT / "dist" / "Jarvis-Setup.exe"
FORBIDDEN_NAMES = {".env", "settings.json", "settings.json.bak", "jarvis.db"}
FORBIDDEN_SUFFIX = (".db", ".db-wal", ".db-shm", ".log", ".dpapi")
MODEL_NAMES = {"model.bin", "kokoro-v1.0.onnx", "voices-v1.0.bin"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_package() -> list[str]:
    """Nomes proibidos; modelos de voz; e conferência por hash contra os dados reais desta máquina (data\\ e .env)."""
    problems, files = [], [p for p in PROGRAM.rglob("*") if p.is_file()]
    for p in files:
        low = p.name.lower()
        if low in FORBIDDEN_NAMES or low.endswith(FORBIDDEN_SUFFIX) or low.startswith("api_key"):
            problems.append(f"arquivo pessoal no pacote: {p.relative_to(PROGRAM)}")
        if low in MODEL_NAMES or (p.parent.name.startswith("faster-whisper")):
            problems.append(f"modelo de voz no pacote: {p.relative_to(PROGRAM)}")
    sources = [ROOT / ".env"] + (list((ROOT / "data").rglob("*")) if (ROOT / "data").exists() else [])
    mine = {}
    for src in sources:
        if src.is_file() and src.stat().st_size:
            mine.setdefault(src.stat().st_size, {})[sha256(src)] = src.name
    for p in files:  # só calcula o hash de quem tem o mesmo tamanho de algum arquivo seu
        same = mine.get(p.stat().st_size)
        if same and sha256(p) in same:
            problems.append(f"conteúdo idêntico a um arquivo seu ({same[sha256(p)]}): {p.relative_to(PROGRAM)}")
    return problems


def main() -> int:
    if not SETUP.is_file() or not PROGRAM.is_dir():
        print("[ERRO] dist\\Jarvis ou dist\\Jarvis-Setup.exe não existe; rode o build antes.")
        return 1
    problems = check_package()
    if problems:
        print("[ERRO] O pacote não pode ser publicado:\n  " + "\n  ".join(problems))
        return 1
    out = ROOT / "releases" / VERSION
    out.mkdir(parents=True, exist_ok=True)
    target = out / SETUP.name
    shutil.copy2(SETUP, target)
    digest = sha256(target)
    (out / f"{SETUP.name}.sha256").write_text(f"{digest} *{SETUP.name}\n", encoding="ascii")
    size_mb = target.stat().st_size / 1e6
    installed_mb = sum(p.stat().st_size for p in PROGRAM.rglob("*") if p.is_file()) / 1e6
    (out / "NOTA.txt").write_text(
        f"Jarvis {VERSION} — {date.today():%d/%m/%Y}\n\nInstalador: {SETUP.name} ({size_mb:.0f} MB; instalado ~{installed_mb:.0f} MB)\nSHA256: {digest}\n\n"
        "Instala por usuário (sem administrador). Dados, chave e modelos ficam em %APPDATA%\\Jarvis (o desinstalador não os apaga).\n"
        "Os modelos de voz NÃO vêm no instalador: copie para %APPDATA%\\Jarvis\\models ou indique o caminho em Configurações.\n"
        "Sem assinatura digital: o SmartScreen do Windows pode avisar; antivírus podem alertar programas feitos com PyInstaller.\n"
        "Conferência automática: nenhum .env, banco, configuração pessoal, chave, log ou modelo de voz dentro do pacote.\n", encoding="utf-8")
    print(f"releases\\{VERSION}\\: {target.name} {size_mb:.0f} MB  sha256 {digest[:16]}…  (conferência do conteúdo: OK)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
