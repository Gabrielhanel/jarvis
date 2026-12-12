"""Mede a palavra de ativação em gravações .wav, usando a MESMA VAD, o mesmo STT e a mesma regra do app.

  python scripts/avaliar_wake.py --wav-dir pasta --fonte voz-real [--nome-sozinho] [--model small]

Nomes dos arquivos: sim_*.wav = você chama o Jarvis (deve ativar); nao_*.wav = não chama (TV, conversa, silêncio).
Saída: taxa de ativação, falsos positivos por hora e tempo de decisão por trecho. O texto reconhecido só é
mostrado com --mostrar. Poucos minutos de áudio negativo não medem "falsos por hora": use ao menos 1 h."""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from app.core.config import MODELS_DIR, VoiceConfig  # noqa: E402
from app.services.vad_service import VADService  # noqa: E402
from app.services.voice_service import VoiceEvent, VoicePipeline, VoiceState  # noqa: E402
from app.services.wakeword_service import WakeWordService  # noqa: E402


def evaluate(files, read_wav, stt, cfg, show=False) -> dict:
    positives = hits = false_positives = segments = 0
    negative_s, decide = 0.0, []
    for path in files:
        activations = []
        wake = WakeWordService(lambda a: stt.transcribe(a, fast=True), cfg)
        original = wake.check_audio

        def timed(audio, original=original, wake=wake):
            t0 = time.monotonic()
            result = original(audio)
            decide.append(time.monotonic() - t0)
            if show:
                print(f"    {path.name}: {wake.last_text!r} -> {'ATIVOU' if result.found else 'ignorou'}")
            return result

        wake.check_audio = timed
        pipe = VoicePipeline(cfg, None, VADService(cfg), stt, wake, lambda ev, *a: activations.append(ev) if ev is VoiceEvent.WAKE_WORD_DETECTED else None)
        pipe.state = VoiceState.WAITING_WAKEWORD
        audio = read_wav(path)
        tail = np.zeros(cfg.sample_rate * (cfg.silence_ms + 500) // 1000, np.int16)  # encerra a fala que termina junto com o arquivo
        signal, n = np.concatenate([audio, tail]), cfg.frame_samples
        for i in range(0, len(signal) - n + 1, n):
            pipe._on_frame(signal[i:i + n])
            if pipe.state is not VoiceState.WAITING_WAKEWORD:
                pipe._back_to_waiting()
        if path.name.lower().startswith("sim"):
            positives += 1
            hits += bool(activations)
        else:
            negative_s += len(audio) / cfg.sample_rate
            false_positives += len(activations)
    return {"positivos": positives, "ativados": hits, "taxa_ativacao": round(hits / positives, 3) if positives else None,
            "audio_negativo_min": round(negative_s / 60, 2), "falsos_positivos": false_positives,
            "falsos_por_hora": round(false_positives * 3600 / negative_s, 2) if negative_s else None,
            "decisao_media_s": round(float(np.mean(decide)), 2) if decide else None}


def main() -> int:
    from stt_benchmark import read_wav16k

    from app.services.stt_service import STTError, STTService
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav-dir", required=True)
    ap.add_argument("--fonte", required=True, choices=("sintetico", "voz-real"))
    ap.add_argument("--model", default=VoiceConfig().stt_model)
    ap.add_argument("--models-dir", default=str(MODELS_DIR))
    ap.add_argument("--nome-sozinho", action="store_true", help="aceitar só 'Jarvis' (listening.wake_allow_name_only)")
    ap.add_argument("--mostrar", action="store_true")
    a = ap.parse_args()
    files = sorted(p for p in Path(a.wav_dir).glob("*.wav") if p.name.lower().startswith(("sim", "nao")))
    if not files:
        print("Nenhum sim_*.wav ou nao_*.wav na pasta.")
        return 2
    cfg = VoiceConfig(stt_model=a.model, stt_model_dir=str(Path(a.models_dir) / f"faster-whisper-{a.model}"), wake_allow_name_only=a.nome_sozinho)
    try:
        stt = STTService(cfg)
        stt.load()
    except STTError as exc:
        print(f"ERRO: {exc}")
        return 1
    print(f"fonte={a.fonte}  modelo={a.model}  nome_sozinho={a.nome_sozinho}  " + "  ".join(f"{k}={v}" for k, v in evaluate(files, read_wav16k, stt, cfg, a.mostrar).items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
