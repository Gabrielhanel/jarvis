"""Sessão prolongada do aplicativo REAL (main.py), isolada e sem tocar em nada seu.

  python scripts/sessao_longa.py --minutos 10 --relatorio sessao.json

Usa uma cópia temporária do código, banco e configurações novos, microfone, voz, atalho e rede desligados, sem chave de
IA e com um cofre falso. Envia mensagens locais como se fossem digitadas e confere: nada de erro no log, toda mensagem
gravada no banco, banco íntegro e memória do processo."""
import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MESSAGES = ("Que horas são?", "Que dia é hoje?", "O que você consegue fazer?", "Lembre que meu editor preferido é o VS Code",
            "O que você sabe sobre mim?", "Bom dia", "Como está o tempo?", "Quais são meus compromissos de hoje?", "Verifica meus e-mails",
            "Conte uma curiosidade sobre o espaço")


def child(report: str, minutes: float) -> int:
    sys.path.insert(0, str(ROOT))
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    import main
    from app.ui.main_window import MainWindow

    from app.integrations.secrets import MemorySecretStore  # o cofre do sistema nunca é consultado nesta sessão

    main.KeyringSecretStore = MemorySecretStore
    sent, samples = [], []

    def memory_mb():
        sys.path.insert(0, str(ROOT / "scripts"))
        from comparar_stt import peak_memory_mb
        return round(peak_memory_mb(), 1)

    original_show = MainWindow.show

    def show(self):
        original_show(self)
        end = time.monotonic() + minutes * 60

        def step():
            if time.monotonic() >= end:
                QApplication.instance().quit()
                return
            if not self.ai_busy:
                text = MESSAGES[len(sent) % len(MESSAGES)]
                self.submit_text(text, source="texto")
                sent.append(text)
                if len(sent) % 50 == 1:
                    samples.append({"mensagens": len(sent), "memoria_pico_mb": memory_mb()})

        timer = QTimer(self)
        timer.timeout.connect(step)
        timer.start(400)

    MainWindow.show = show
    started = time.monotonic()
    code = main.main()
    db = sqlite3.connect(ROOT / "data" / "jarvis.db")
    users = db.execute("select count(*) from messages where role='user'").fetchone()[0]
    integrity = db.execute("pragma integrity_check").fetchone()[0]
    db.close()
    log = (ROOT / "data" / "logs" / "jarvis.log").read_text(encoding="utf-8")
    bad = [line for line in log.splitlines() if " ERROR " in line or " CRITICAL " in line]
    result = {"saida": code, "duracao_min": round((time.monotonic() - started) / 60, 2), "mensagens_enviadas": len(sent),
              "mensagens_no_banco": users, "integridade": integrity, "erros_no_log": len(bad), "exemplos_de_erro": bad[:5],
              "linhas_de_log": len(log.splitlines()), "memoria": samples + [{"mensagens": len(sent), "memoria_pico_mb": memory_mb()}]}
    Path(report).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if code == 0 and users == len(sent) and integrity == "ok" and not bad else 1


def main_() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutos", type=float, default=10.0)
    ap.add_argument("--relatorio", default="sessao.json")
    ap.add_argument("--filho", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.filho:
        return child(a.relatorio, a.minutos)
    report = Path(a.relatorio).resolve()
    with tempfile.TemporaryDirectory(prefix="jarvis_sessao_") as tmp:
        sandbox = Path(tmp)
        shutil.copytree(ROOT / "app", sandbox / "app", ignore=shutil.ignore_patterns("__pycache__"))
        (sandbox / "scripts").mkdir()
        for name in ("sessao_longa.py", "comparar_stt.py"):
            shutil.copy(ROOT / "scripts" / name, sandbox / "scripts" / name)
        shutil.copy(ROOT / "main.py", sandbox / "main.py")
        (sandbox / "data").mkdir()
        (sandbox / "data" / "settings.json").write_text(json.dumps(
            {"mode": "OFFLINE", "listening": {"enabled": False}, "tts": {"enabled": False}, "shortcut": {"enabled": False}}), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC")}
        env.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        done = subprocess.run([sys.executable, str(sandbox / "scripts" / "sessao_longa.py"), "--filho", "--minutos", str(a.minutos),
                               "--relatorio", str(report)], env=env, capture_output=True, text=True, encoding="utf-8", timeout=a.minutos * 60 + 120)
        if report.is_file():
            print(report.read_text(encoding="utf-8"))
        if done.returncode:
            print(done.stdout[-1500:], done.stderr[-2500:])
        return done.returncode


if __name__ == "__main__":
    sys.exit(main_())
