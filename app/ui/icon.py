"""Ícone do Jarvis: o olho do robô (anel ciano e lente escura) num quadrado escuro. Desenhado por código em cada tamanho
(a espessura do anel é ajustada para ficar legível de 16 a 256 px), e salvo em assets/icon/ por scripts/gerar_icone.py."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QImage, QPainter, QPen, QRadialGradient

SIZES = (16, 24, 32, 48, 64, 128, 256)
CYAN, BG_TOP, BG_BOTTOM = QColor("#38d0ff"), QColor("#0d1626"), QColor("#050a14")


def draw_icon(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = float(size)
    pad = s * 0.03
    body = QRectF(pad, pad, s - 2 * pad, s - 2 * pad)
    radius = s * 0.22
    gradient = QRadialGradient(QPointF(s * 0.35, s * 0.28), s * 0.9)
    gradient.setColorAt(0, BG_TOP)
    gradient.setColorAt(1, BG_BOTTOM)
    p.setBrush(QBrush(gradient))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(body, radius, radius)
    c = QPointF(s / 2, s / 2)
    ring_r = s * 0.31
    ring_w = max(1.6, s * (0.115 if size <= 32 else 0.085))  # pequeno: anel mais grosso
    if size >= 48:  # brilho suave atrás do anel
        glow = QRadialGradient(c, s * 0.46)
        glow.setColorAt(0.55, QColor(56, 208, 255, 70))
        glow.setColorAt(1, QColor(56, 208, 255, 0))
        p.setBrush(QBrush(glow))
        p.drawEllipse(c, s * 0.46, s * 0.46)
    p.setBrush(QColor("#02060d"))
    p.setPen(QPen(CYAN, ring_w))
    p.drawEllipse(c, ring_r, ring_r)  # anel + lente escura
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(CYAN)
    p.drawEllipse(c, s * (0.095 if size > 16 else 0.12), s * (0.095 if size > 16 else 0.12))  # íris
    if size >= 32:  # reflexo
        p.setBrush(QColor(255, 255, 255, 190))
        p.drawEllipse(QPointF(s * 0.5 - s * 0.035, s * 0.5 - s * 0.035), s * 0.022, s * 0.022)
    p.end()
    return img


def resource_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base / "assets" / "icon"


def app_icon() -> QIcon:
    """O .ico do pacote; se faltar, desenha na hora (o app nunca fica sem ícone)."""
    path = resource_dir() / "jarvis.ico"
    icon = QIcon(str(path)) if path.is_file() else QIcon()
    if icon.isNull():
        from PySide6.QtGui import QPixmap
        icon = QIcon()
        for size in SIZES:
            icon.addPixmap(QPixmap.fromImage(draw_icon(size)))
    return icon
