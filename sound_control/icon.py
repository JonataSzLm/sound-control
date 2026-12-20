"""Ícone do app: desenhado em código, usado na janela, na bandeja e no .exe."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPixmap

BARS = (0.28, 0.55, 0.78, 0.46, 0.24)  # alturas relativas das barras de áudio


def draw(size: int, top: str = "#818cf8", bottom: str = "#4f46e5") -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    grad = QLinearGradient(QPointF(0, 0), QPointF(0, size))
    grad.setColorAt(0, QColor(top))
    grad.setColorAt(1, QColor(bottom))
    p.setBrush(grad)
    m = size * 0.04
    p.drawRoundedRect(QRectF(m, m, size - 2 * m, size - 2 * m), size * 0.24, size * 0.24)
    p.setBrush(QColor("white"))
    bw, gap = size * 0.09, size * 0.045
    x = (size - (5 * bw + 4 * gap)) / 2
    for h in BARS:
        bh = size * h * 0.78
        p.drawRoundedRect(QRectF(x, (size - bh) / 2, bw, bh), bw / 2, bw / 2)
        x += bw + gap
    p.end()
    return img


def make_icon(top: str = "#818cf8", bottom: str = "#4f46e5") -> QIcon:
    icon = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(QPixmap.fromImage(draw(s, top, bottom)))
    return icon
