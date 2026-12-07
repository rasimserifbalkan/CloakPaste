"""5.10: the About window links to the site's full file names (EN /<code>/privacy.html, /<code>/licenses.html;
TR /tr/<code>/gizlilik.html, /tr/<code>/lisanslar.html). The four addresses are fixed here, and the window is
shown to really use them in the UI language."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import re  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

from pasteguard import baglantilar, ceviri  # noqa: E402
from pasteguard.arayuz.hakkinda import HakkindaPenceresi  # noqa: E402

ADRESLER = {
    "en": ("https://gelkansoft.com/cloakpaste/privacy.html", "https://gelkansoft.com/cloakpaste/licenses.html"),
    "tr": ("https://gelkansoft.com/tr/cloakpaste/gizlilik.html", "https://gelkansoft.com/tr/cloakpaste/lisanslar.html"),
}


@pytest.mark.parametrize("dil", ["en", "tr"])
def test_hakkinda_tam_dosya_adlari(dil, tmp_path):
    gizlilik, lisanslar = ADRESLER[dil]
    assert baglantilar.adres("gizlilik", dil) == gizlilik
    assert baglantilar.adres("lisanslar", dil) == lisanslar
    QApplication.instance() or QApplication([])
    ceviri.yukle(dil)
    try:
        pencere = HakkindaPenceresi("x", tmp_path)
        hedefler = {h for etiket in pencere.findChildren(QLabel) for h in re.findall(r'href="([^"]+)"', etiket.text())}
        assert gizlilik in hedefler and lisanslar in hedefler
        pencere.close()
    finally:
        ceviri.yukle("tr")
