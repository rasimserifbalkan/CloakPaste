"""The "Start with Windows" row, shared by Settings and the intro.

Site build: a switch writing the HKCU Run value (sistem/baslangic.py). Store build (MSIX): the package
declares a StartupTask that Windows owns, switched on by the user in Settings > Startup apps; the row
opens that page instead (a Run value written from inside the package would not start the app).
"""

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

from ..ceviri import D
from ..sistem import baslangic, paket
from .bilesenler import Anahtar, AyarSatiri, Dugme

BASLANGIC_AYARLARI = "ms-settings:startupapps"


def baslangic_satiri():
    """(row, switch); the switch is None in the Store build."""
    if paket.paketli():
        dugme = Dugme(D("ayarlar.baslangic.store_ac"))
        dugme.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(BASLANGIC_AYARLARI)))
        return AyarSatiri(D("ayarlar.baslangic"), D("ayarlar.baslangic.store_aciklama"), dugme), None
    anahtar = Anahtar()
    anahtar.setChecked(baslangic.acik_mi())
    anahtar.toggled.connect(baslangic.ayarla)
    return AyarSatiri(D("ayarlar.baslangic"), D("ayarlar.baslangic.aciklama"), anahtar), anahtar
