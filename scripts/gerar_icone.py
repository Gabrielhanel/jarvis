"""Gera assets/icon/jarvis.ico (16 a 256 px, PNG dentro do ICO) e jarvis_256.png a partir de app/ui/icon.py.  python scripts/gerar_icone.py"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QGuiApplication

from app.ui.icon import SIZES, draw_icon

app = QGuiApplication([])
out = ROOT / "assets" / "icon"
out.mkdir(parents=True, exist_ok=True)
pngs = []
for size in SIZES:
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    draw_icon(size).save(buf, "PNG")
    pngs.append((size, bytes(buf.data())))
header = struct.pack("<HHH", 0, 1, len(pngs))
offset, entries, blobs = 6 + 16 * len(pngs), b"", b""
for size, data in pngs:
    entries += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset + len(blobs))
    blobs += data
(out / "jarvis.ico").write_bytes(header + entries + blobs)
draw_icon(256).save(str(out / "jarvis_256.png"))
print("gravado", out / "jarvis.ico", len(header + entries + blobs), "bytes;", len(pngs), "tamanhos")
