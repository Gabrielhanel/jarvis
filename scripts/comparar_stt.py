"""Compara tamanhos do Whisper nos MESMOS arquivos .wav: carga, latência, erro de palavras (WER) e memória.

  python scripts/comparar_stt.py --wav-dir pasta --fonte voz-real --models base,small,medium --csv resultado.csv

Os .wav seguem o nome do stt_benchmark.py (01_*.wav = 1ª frase de referência, ...). Modelo ausente é apenas listado como
ausente: nada é baixado. `--fonte` é obrigatória e vai para o CSV: medida com voz sintética NÃO representa a sua voz.
Cada modelo roda num processo próprio, para a memória de um não contar no outro."""
import argparse
import csv
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from app.core.config import MODELS_DIR, VoiceConfig  # noqa: E402


def peak_memory_mb() -> float:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                (n, ctypes.c_size_t) for n in ("peak_ws", "ws", "ppp", "pp", "pnpp", "pnp", "pf", "peak_pf")]

        c = Counters(cb=ctypes.sizeof(Counters))
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi")
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return c.peak_ws / 2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def measure(model: str, models_dir: Path, wav_dir: Path, threads: int, beam: int, repeats: int) -> dict:
    from stt_benchmark import evaluate_wavs

    from app.services.stt_service import STTService
    cfg = VoiceConfig(stt_model=model, stt_model_dir=str(models_dir / f"faster-whisper-{model}"), stt_threads=threads, stt_beam_size=beam)
    stt = STTService(cfg)
    t0 = time.monotonic()
    stt.load()
    load_s = time.monotonic() - t0
    rows = []
    for _ in range(repeats):
        rows += evaluate_wavs(stt.transcribe, wav_dir)
    if not rows:
        raise SystemExit("nenhum .wav numerado (01_*.wav ...) na pasta")
    seconds = [r["inferencia_s"] for r in rows]
    return {"modelo": model, "threads": threads, "beam": beam, "carga_s": round(load_s, 2), "amostras": len(rows),
            "latencia_mediana_s": round(statistics.median(seconds), 2), "latencia_max_s": round(max(seconds), 2),
            "wer_medio": round(statistics.mean(r["wer"] for r in rows), 3), "corretas": sum(r["resultado"] == "correto" for r in rows),
            "memoria_pico_mb": round(peak_memory_mb())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav-dir", required=True)
    ap.add_argument("--fonte", required=True, choices=("sintetico", "voz-real"))
    ap.add_argument("--models", default="base,small,medium")
    ap.add_argument("--models-dir", default=str(MODELS_DIR))
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--beam", type=int, default=VoiceConfig().stt_beam_size)
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--csv")
    ap.add_argument("--um", help=argparse.SUPPRESS)  # uso interno: mede um modelo e imprime JSON
    a = ap.parse_args()
    if a.um:
        print(json.dumps(measure(a.um, Path(a.models_dir), Path(a.wav_dir), a.threads, a.beam, a.repeats)))
        return 0
    rows, missing = [], []
    for model in a.models.split(","):
        if not (Path(a.models_dir) / f"faster-whisper-{model}" / "model.bin").is_file():
            missing.append(model)
            continue
        out = subprocess.run([sys.executable, __file__, "--um", model, "--wav-dir", a.wav_dir, "--fonte", a.fonte, "--models-dir", a.models_dir,
                              "--threads", str(a.threads), "--beam", str(a.beam), "--repeats", str(a.repeats)], capture_output=True, text=True, encoding="utf-8")
        if out.returncode:
            print(f"{model}: falhou\n{out.stderr[-800:]}")
            return 1
        rows.append(dict(json.loads(out.stdout.strip().splitlines()[-1]), fonte=a.fonte))
    for r in rows:
        print("  ".join(f"{k}={v}" for k, v in r.items()))
    if missing:
        print(f"Ausentes (não comparados): {', '.join(missing)}. Baixe com python scripts/download_model.py <tamanho>.")
    if a.csv and rows:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
