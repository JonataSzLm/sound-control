"""Gera assets/icon.ico (multi-tamanho) a partir do desenho em sound_control/icon.py."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QBuffer, QByteArray, QIODevice  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402

from sound_control.icon import draw  # noqa: E402

app = QGuiApplication([])
sizes = (16, 24, 32, 48, 64, 128, 256)
pngs = []
for s in sizes:
    ba, buf = QByteArray(), QBuffer()
    buf.setBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    draw(s).save(buf, "PNG")
    pngs.append(bytes(ba))

# contêiner ICO com PNGs embutidos
out = Path(ROOT / "assets" / "icon.ico")
out.parent.mkdir(exist_ok=True)
data = struct.pack("<HHH", 0, 1, len(sizes))
offset = 6 + 16 * len(sizes)
for s, png in zip(sizes, pngs):
    data += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(png), offset)
    offset += len(png)
out.write_bytes(data + b"".join(pngs))
print("gerado", out, out.stat().st_size, "bytes")
