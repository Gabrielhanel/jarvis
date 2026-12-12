# PyInstaller. Rodar a partir de codigo\ (ver packaging\build.cmd). Fica de fora de propósito: .env, data\ (banco, settings, logs),
# assets\models (modelos de voz) e tests.
import os
from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = os.path.dirname(SPECPATH)  # a pasta codigo\
datas = [(os.path.join(ROOT, "VERSION"), "."), (os.path.join(ROOT, "app", "ui", "robot3d"), "app/ui/robot3d"), (os.path.join(ROOT, "assets", "icon"), "assets/icon")]
binaries, hidden = [], collect_submodules("app") + ["PySide6.QtQuick3D", "PySide6.QtQuickWidgets", "PySide6.QtQuick", "PySide6.QtQml"]
for pkg in ("faster_whisper", "ctranslate2", "onnxruntime", "kokoro_onnx", "espeakng_loader", "phonemizer", "sounddevice", "tokenizers", "av"):
    try:
        d, b, h = collect_all(pkg)
        datas, binaries, hidden = datas + d, binaries + b, hidden + h
    except Exception as exc:  # pacote ausente: o app já trata como "recurso indisponível"
        print("aviso: não coletei", pkg, exc)
a = Analysis([os.path.join(ROOT, "main.py")], pathex=[ROOT], datas=datas, binaries=binaries, hiddenimports=hidden,
             excludes=["tkinter", "tests", "pytest", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
                       "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtMultimedia"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Jarvis", console=False, icon=os.path.join(ROOT, "assets", "icon", "jarvis.ico"))
coll = COLLECT(exe, a.binaries, a.datas, name="Jarvis")
