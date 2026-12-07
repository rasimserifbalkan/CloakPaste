"""Shield icon drawn with QPainter, so it stays sharp at every DPI and needs no asset file.
Colours come from the shared Gelkansoft tokens (gelkansoft_tema, 5.15.2); never written here."""

from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

from .gelkansoft_tema import ACIK, KOYU, etkin_belirtecler

_ISARET = {"etkin": "tik", "uyari": "unlem", "duraklatildi": "duraklat"}
_BELIRTEC = {"etkin": "olumlu", "uyari": "uyari", "duraklatildi": "metin_soluk"}


def _takim(koyu):
    """koyu=None: the app's current theme; True/False: a fixed set (the tray follows the taskbar)."""
    return etkin_belirtecler() if koyu is None else (KOYU if koyu else ACIK)


def renk(durum, koyu=None):
    """State colour: "etkin" (protected), "uyari" (findings), "duraklatildi" (paused)."""
    return QColor(getattr(_takim(koyu), _BELIRTEC[durum]))


def _kalkan_yolu(r):
    x, y, w, h = r.x(), r.y(), r.width(), r.height()
    yol = QPainterPath()
    yol.moveTo(x + w / 2, y)
    yol.cubicTo(x + w * 0.72, y + h * 0.10, x + w * 0.88, y + h * 0.12, x + w, y + h * 0.14)
    yol.cubicTo(x + w, y + h * 0.58, x + w * 0.80, y + h * 0.84, x + w / 2, y + h)
    yol.cubicTo(x + w * 0.20, y + h * 0.84, x, y + h * 0.58, x, y + h * 0.14)
    yol.cubicTo(x + w * 0.12, y + h * 0.12, x + w * 0.28, y + h * 0.10, x + w / 2, y)
    yol.closeSubpath()
    return yol


def kalkan_ciz(boyaci, alan, durum, koyu=None):
    """Shield in the state colour with its mark (tick / exclamation / pause) in the page colour."""
    isaret = _ISARET[durum]
    boyaci.save()
    boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
    boyaci.setPen(Qt.PenStyle.NoPen)
    boyaci.setBrush(renk(durum, koyu))
    boyaci.drawPath(_kalkan_yolu(alan))
    w, h = alan.width(), alan.height()
    cx, cy = alan.center().x(), alan.y() + h * 0.48
    kalem = QPen(QColor(_takim(koyu).zemin), max(1.5, w * 0.11))
    kalem.setCapStyle(Qt.PenCapStyle.RoundCap)
    kalem.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    boyaci.setPen(kalem)
    boyaci.setBrush(Qt.BrushStyle.NoBrush)
    if isaret == "tik":
        yol = QPainterPath(QPointF(cx - w * 0.20, cy))
        yol.lineTo(cx - w * 0.04, cy + h * 0.15)
        yol.lineTo(cx + w * 0.22, cy - h * 0.13)
        boyaci.drawPath(yol)
    elif isaret == "unlem":
        boyaci.drawLine(QPointF(cx, cy - h * 0.20), QPointF(cx, cy + h * 0.04))
        boyaci.drawPoint(QPointF(cx, cy + h * 0.20))
    else:
        boyaci.drawLine(QPointF(cx - w * 0.10, cy - h * 0.14), QPointF(cx - w * 0.10, cy + h * 0.14))
        boyaci.drawLine(QPointF(cx + w * 0.10, cy - h * 0.14), QPointF(cx + w * 0.10, cy + h * 0.14))
    boyaci.restore()


def kalkan_simgesi(durum="etkin", koyu=None):
    simge = QIcon()
    for boy in (16, 20, 24, 32, 48, 64, 256):
        pixmap = QPixmap(boy, boy)
        pixmap.fill(Qt.GlobalColor.transparent)
        boyaci = QPainter(pixmap)
        pay = boy * 0.06
        kalkan_ciz(boyaci, QRectF(pay, pay, boy - 2 * pay, boy - 2 * pay), durum, koyu)
        boyaci.end()
        simge.addPixmap(pixmap)
    return simge


_UYGULAMA_SVG = Path(__file__).resolve().parent / "simge.svg"   # araclar/simge.py writes it (shared frame)
_uygulama = None


def uygulama_simgesi():
    """The application icon (same glyph and frame as the exe and the website) for windows and the
    About box. Rendered with QtSvg itself, so it needs no image-format plugin in the compiled program."""
    global _uygulama
    if _uygulama is None:
        from PySide6.QtSvg import QSvgRenderer
        cizici = QSvgRenderer(str(_UYGULAMA_SVG))
        _uygulama = QIcon()
        for boy in (16, 20, 24, 32, 48, 64, 256):
            pixmap = QPixmap(boy, boy)
            pixmap.fill(Qt.GlobalColor.transparent)
            boyaci = QPainter(pixmap)
            boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
            cizici.render(boyaci, QRectF(0, 0, boy, boy))
            boyaci.end()
            _uygulama.addPixmap(pixmap)
    return _uygulama
