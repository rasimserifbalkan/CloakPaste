"""Settings written by the MCP server (another process) while the user edits the window.
Qt runs offscreen: its clipboard is in-process, the real clipboard is not touched."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pasteguard import ceviri  # noqa: E402
from pasteguard.arayuz import tepsi  # noqa: E402
from pasteguard.cekirdek import ayarlar as ayar_dosyasi  # noqa: E402
from pasteguard.cekirdek.ayarlar import Ayarlar  # noqa: E402


@pytest.fixture
def denetci(tmp_path):
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ceviri.yukle("tr")
    ayar_dosyasi.kaydet(Ayarlar(kapali_turler=["eposta", "tckn"], sozluk=["Eski Terim", "Silinecek"]),
                        tmp_path / "ayarlar.json")
    d = tepsi.Denetci(tmp_path)
    d._ayarlari_ac()
    d._pencere.move(-4000, -4000)
    yield d
    d._adres.kapat()
    d._pencere.close()


def _dis_yazim(d, **degisiklik):
    """What the MCP server does: read, change, write. The watcher's signal is not processed
    yet, which is the racy case."""
    a, _ = ayar_dosyasi.yukle(d._ayar_yolu)
    for k, v in degisiklik.items():
        setattr(a, k, v(a))
    ayar_dosyasi.kaydet(a, d._ayar_yolu)


def _dosya(d):
    return ayar_dosyasi.yukle(d._ayar_yolu)[0]


def test_yazarken_eklenen_terim_kaybolmaz(denetci):
    p = denetci._pencere
    p._sozluk.setPlainText("Eski Terim\nSilinecek\nYeni Terim")  # typing: save pending
    assert p._kaydet.isActive()
    _dis_yazim(denetci, sozluk=lambda a: a.sozluk + ["MCP Terimi"])
    p._kaydet.stop()
    p._sozlugu_kaydet()  # the timer fires before the watcher's signal
    assert _dosya(denetci).sozluk == ["Eski Terim", "Silinecek", "Yeni Terim", "MCP Terimi"]


def test_kullanicinin_silmesi_geri_gelmez(denetci):
    p = denetci._pencere
    p._sozluk.setPlainText("Eski Terim")  # user deleted "Silinecek", save pending
    _dis_yazim(denetci, sozluk=lambda a: a.sozluk + ["MCP Terimi"])
    denetci._ayar_dosyasi_degisti()  # the watcher's signal arrives while typing
    assert p._sozluk.toPlainText() == "Eski Terim\nMCP Terimi"
    assert p._kaydet.isActive()
    p._kaydet.stop()
    p._sozlugu_kaydet()
    assert _dosya(denetci).sozluk == ["Eski Terim", "MCP Terimi"]


def test_anahtar_cevirmek_dis_degisikligi_ezmez(denetci):
    _dis_yazim(denetci, kapali_turler=lambda a: [t for t in a.kapali_turler if t != "eposta"])
    denetci._pencere._tur_anahtarlari["tckn"].setChecked(True)  # user switches tckn on
    assert _dosya(denetci).kapali_turler == []
    assert denetci._pencere._tur_anahtarlari["eposta"].isChecked()
