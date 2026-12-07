"""Microsoft Store build (MSIX): package detection, "site build installed too" told once and nothing
changed, the start-up row opening Windows Settings instead of writing a Run value."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json  # noqa: E402
import re  # noqa: E402
import winreg  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtGui import QDesktopServices  # noqa: E402
from PySide6.QtWidgets import QApplication, QSystemTrayIcon  # noqa: E402

from pasteguard import ceviri  # noqa: E402
from pasteguard.arayuz import baslangic_satiri as satir_modulu  # noqa: E402
from pasteguard.arayuz import tepsi  # noqa: E402
from pasteguard.sistem import baslangic, paket  # noqa: E402
from pasteguard.sistem.pencere import OnPlan  # noqa: E402

KOK = Path(__file__).resolve().parent.parent
TEST_KAYDI = r"Software\Gelkansoft\CloakPasteTestPaket"


def test_paket_disinda_paketli_degil():
    assert paket.aile_adi() is None and paket.paketli() is False


def test_disaridan_yol(tmp_path, monkeypatch):
    """Measured rule: a folder the packaged app creates is in Packages\\<family>\\LocalCache\\Local\\...;
    an already existing (site build) folder is used in place. Outside a package nothing changes."""
    aile = "GelkanSoft.CloakPaste_795sycc9y81sr"
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    veri = tmp_path / "CloakPaste"
    monkeypatch.setattr(paket, "aile_adi", lambda: None)
    assert paket.disaridan_yol(veri) == veri
    monkeypatch.setattr(paket, "aile_adi", lambda: aile)
    assert paket.disaridan_yol(veri) == veri                          # shared real folder (site build)
    ozel = tmp_path / "Packages" / aile / "LocalCache" / "Local" / "CloakPaste"
    ozel.mkdir(parents=True)
    assert paket.disaridan_yol(veri) == ozel                          # fresh Store install
    assert paket.disaridan_yol(Path(r"D:\baska\yer")) == Path(r"D:\baska\yer")


def test_site_appid_kurulum_ile_ayni():
    iss = (KOK / "araclar" / "kurulum.iss").read_text(encoding="utf-8")
    appid = re.search(r'#define AppId "\{(\{[0-9A-F-]+\})"', iss).group(1)
    assert paket.SITE_APPID == appid


def test_site_surumu_kaydi_okunur(monkeypatch):
    monkeypatch.setattr(paket, "_SITE_KAYDI", TEST_KAYDI)
    try:
        assert paket.site_surumu_kurulu() is False
        winreg.CreateKey(winreg.HKEY_CURRENT_USER, TEST_KAYDI).Close()
        assert paket.site_surumu_kurulu() is True
    finally:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_KAYDI)
        except FileNotFoundError:
            pass


@pytest.fixture
def denetci(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ceviri.yukle("tr")
    monkeypatch.setattr(tepsi, "on_plan", lambda: OnPlan(r"C:\x\Code.exe", "x", 0))
    monkeypatch.setattr(tepsi.Denetci, "_ilk_acilis", lambda self: None)
    d = tepsi.Denetci(tmp_path)
    mesajlar = []
    monkeypatch.setattr(d._tepsi, "showMessage", lambda *a: mesajlar.append(a))
    yield d, mesajlar, tmp_path
    d._adres.kapat()


@pytest.mark.parametrize("paketli,site", [(True, True), (False, True), (True, False)])
def test_site_surumu_bir_kez_soylenir_hicbir_sey_degismez(denetci, monkeypatch, paketli, site):
    d, mesajlar, dizin = denetci
    monkeypatch.setattr(paket, "paketli", lambda: paketli)
    monkeypatch.setattr(paket, "site_surumu_kurulu", lambda: site)
    yazilan = []
    monkeypatch.setattr(baslangic, "ayarla", lambda acik: yazilan.append(acik))   # nothing is switched
    d._site_surumu_bildir()
    d._site_surumu_bildir()                                   # a second start: not again
    beklenen = 1 if (paketli and site) else 0
    assert len(mesajlar) == beklenen and yazilan == []
    if beklenen:
        assert mesajlar[0][1] == ceviri.D("store.site_surumu")
        assert mesajlar[0][2] == QSystemTrayIcon.MessageIcon.Information
        assert json.loads((dizin / "ayarlar.json").read_text(encoding="utf-8"))["site_surumu_bildirildi"] is True


def test_store_surumunde_baslangic_windows_ayarlarini_acar(monkeypatch):
    QApplication.instance() or QApplication([])
    ceviri.yukle("tr")
    acilan, yazilan = [], []
    monkeypatch.setattr(paket, "paketli", lambda: True)
    monkeypatch.setattr(QDesktopServices, "openUrl", staticmethod(lambda url: acilan.append(url.toString())))
    monkeypatch.setattr(baslangic, "ayarla", lambda acik: yazilan.append(acik))
    satir, anahtar = satir_modulu.baslangic_satiri()
    assert anahtar is None
    dugme = satir.findChild(satir_modulu.Dugme)
    dugme.click()
    assert acilan == ["ms-settings:startupapps"] and yazilan == []    # no Run value from the package


def test_site_surumunde_baslangic_anahtar(monkeypatch):
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(paket, "paketli", lambda: False)
    monkeypatch.setattr(baslangic, "acik_mi", lambda: False)
    satir, anahtar = satir_modulu.baslangic_satiri()
    assert anahtar is not None and anahtar.isChecked() is False
