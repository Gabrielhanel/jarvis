"""Aviso de modelo de voz ausente (faixa com botões) e as duas ações: escolher a pasta e copiar para a pasta do Jarvis.
Os diálogos são injetáveis para teste. Nada é baixado."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox, QProgressDialog, QApplication

from app.core import models_setup as ms
from app.core import config as _cfg
from app.core.config import MODELS_DIR

PROGRAM_DIR = getattr(_cfg, "PROGRAM_DIR", None)  # só existe no programa instalado


def _gb(n: int) -> str:
    return f"{n / 1e9:.1f} GB"


class ModelsSetup:
    def __init__(self, window, config, *, pick_dir=None, say=None, ask=None) -> None:
        self.window, self.config = window, config
        self._pick = pick_dir or self._pick_dir
        self._say = say or (lambda title, text: QMessageBox.information(window, title, text))
        self._ask = ask or (lambda title, text: QMessageBox.question(window, title, text) == QMessageBox.StandardButton.Yes)
        window.models_choose_requested.connect(self.choose_folder)
        window.models_copy_requested.connect(self.copy_to_jarvis)

    def _pick_dir(self) -> str:
        start = next(iter(ms.candidate_dirs(PROGRAM_DIR)), Path.home())
        return QFileDialog.getExistingDirectory(self.window, "Pasta que contém faster-whisper-medium e kokoro", str(start))

    def _source(self):
        folder = self._pick()
        if not folder:
            return None
        found = ms.find_models(folder)
        if not found:
            self._say("Pasta sem os modelos", "Essa pasta não tem os modelos. Escolha a pasta que contém “faster-whisper-medium” "
                      "(com model.bin) e “kokoro” (com kokoro-v1.0.onnx e voices-v1.0.bin).")
        return (Path(folder), found) if found else None

    def choose_folder(self) -> bool:
        """Usa os modelos onde estão (grava o caminho nas configurações; nada é copiado)."""
        picked = self._source()
        if not picked:
            return False
        _root, found = picked
        self.config.set("listening.stt_model_dir", str(found["stt"]))
        self.config.set("tts.model_path", str(found["model"]))
        self.config.set("tts.voices_path", str(found["voices"]))
        self.config.save()
        self.window.hide_models_notice()
        self._say("Pasta dos modelos salva", "Pronto. Feche e abra o Jarvis para carregar a voz.")
        return True

    def copy_to_jarvis(self) -> bool:
        picked = self._source()
        if not picked:
            return False
        root, _found = picked
        if root.resolve() == MODELS_DIR.resolve():
            self._say("Já está lá", "Esses modelos já estão na pasta do Jarvis. Feche e abra o Jarvis.")
            return True
        size, free = ms.total_size(root), ms.free_space(MODELS_DIR)
        if free < size * 1.05:
            self._say("Sem espaço", f"São necessários {_gb(size)} e há {_gb(free)} livres no disco do Jarvis.")
            return False
        if not self._ask("Copiar os modelos?", f"Copiar {_gb(size)} para {MODELS_DIR}? (Os originais continuam onde estão.)"):
            return False
        bar = QProgressDialog("Copiando os modelos de voz…", "Cancelar", 0, 1000, self.window)
        bar.setWindowTitle("Modelos de voz")
        bar.setMinimumDuration(0)
        bar.setAutoClose(False)

        def progress(done: int, total: int) -> None:
            bar.setValue(int(1000 * done / max(1, total)))
            QApplication.processEvents()

        try:
            ms.copy_models(root, MODELS_DIR, progress, bar.wasCanceled)
        except OSError as exc:
            bar.close()
            self._say("Não consegui copiar", f"{exc.strerror or 'erro de disco'}. Nada foi alterado nos originais.")
            return False
        cancelled = bar.wasCanceled()
        bar.close()
        if cancelled:
            self._say("Cópia cancelada", "A cópia foi interrompida. Você pode repetir; o que já foi copiado é aproveitado.")
            return False
        for key in ("listening.stt_model_dir", "tts.model_path", "tts.voices_path"):
            self.config.set(key, None)  # volta ao padrão: a pasta do Jarvis
        self.config.save()
        self.window.hide_models_notice()
        self._say("Modelos copiados", "Pronto. Feche e abra o Jarvis para carregar a voz.")
        return True
