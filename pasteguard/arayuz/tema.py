"""The product's glue to the shared Gelkansoft theme (proje-baslama-talimatlari.md 5.15.5).

The look itself - tokens, palette, Windows 10/11 style choice, following Windows light/dark - is
the shared package gelkansoft_tema/ (copied unchanged, never patched here). This file only adds
the user's choice from Settings: follow Windows, or force light/dark for this app.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from . import gelkansoft_tema

TERCIHLER = ("sistem", "acik", "koyu")
_kurulu = False


def golge():
    """Alert card drop shadow: the text token, mostly transparent."""
    renk = QColor(gelkansoft_tema.ACIK.metin)
    renk.setAlpha(70)
    return renk


def tercih_uygula(uygulama, tercih="sistem"):
    """Before the first window: install the shared theme once. Later: switch the scheme; the
    shared theme follows colorSchemeChanged and rebuilds the palette itself."""
    global _kurulu
    uygulama.styleHints().setColorScheme({"acik": Qt.ColorScheme.Light, "koyu": Qt.ColorScheme.Dark}
                                         .get(tercih, Qt.ColorScheme.Unknown))
    if not _kurulu:
        _kurulu = True
        gelkansoft_tema.uygula(uygulama)


def stili_uygula(uygulama):
    """Screenshot tools (araclar/) that do not read the user's choice."""
    tercih_uygula(uygulama, "sistem")
