"""Key entry never deletes a valid certificate before the request (etkinlestirme-protokolu.md row 87; the bug
was live in 1.0.2/1.0.3: a Pro user re-entering the key offline lost Pro). Every case goes through anahtar_gir
and is checked on the license file's bytes."""

import threading

import pytest

from pasteguard.lisans_istemcisi import etkinlestirme, lisans
from pasteguard.lisans_istemcisi.lisans import Durum
from tests.lisans_yardimci import pg1
from tests.test_lisans_akisi import ANAHTAR, URUN_OZEL, _bekle, ortam  # noqa: F401  (fixture)

ANAHTAR2 = pg1(URUN_OZEL, lisans_no=43)          # another valid key of the same product
KAPALI = "http://127.0.0.1:1/v1"                  # nothing listens: "server unreachable"


def _bosta(d):
    return d._lisans.bosta()


def _mesajlar(d):
    alinan = []
    d._lisans.degisti.connect(lambda s, m: alinan.append(m[0] if m else None))
    return alinan


def _gir(app, d, anahtar):
    d._lisans.anahtar_gir(anahtar)
    app.processEvents()
    assert _bekle(app, lambda: _bosta(d), 20)
    for _ in range(10):
        app.processEvents()


def _pro_ol(app, d):
    _gir(app, d, ANAHTAR)
    assert _bekle(app, lambda: d._pro)


def _baytlar(d):
    return d._lisans.depo.yol.read_bytes()


def test_a_ayni_anahtar_ulasilamadi_dosya_ayni(ortam, monkeypatch):
    app, d, sunucu = ortam
    _pro_ol(app, d)
    once = _baytlar(d)
    monkeypatch.setattr(etkinlestirme, "ADRES", KAPALI)
    _gir(app, d, ANAHTAR)
    assert _baytlar(d) == once and d._pro


@pytest.mark.parametrize("hal", ["ulasilamadi", "koltuk_dolu", "iade"])
def test_b_gecerli_belge_farkli_anahtar_basarisiz_dosya_ayni(ortam, monkeypatch, hal):
    app, d, sunucu = ortam
    _pro_ol(app, d)
    once = _baytlar(d)
    mesajlar = _mesajlar(d)
    if hal == "ulasilamadi":
        monkeypatch.setattr(etkinlestirme, "ADRES", KAPALI)
    else:
        sunucu.mod = hal
    _gir(app, d, ANAHTAR2)
    assert _baytlar(d) == once and d._pro                  # old key + certificate untouched
    assert f"lisans.mesaj.yeni_anahtar.{'red' if hal == 'iade' else hal}" in mesajlar


def test_c_farkli_anahtar_basari_yeni_anahtar_ve_belge(ortam):
    app, d, sunucu = ortam
    _pro_ol(app, d)
    _gir(app, d, ANAHTAR2)
    dosya = d._lisans.depo.oku()
    bilgi = lisans.belge_coz(dosya.belge, d._lisans.depo.anahtarlar.etkinlestirme)
    assert dosya.anahtar == ANAHTAR2 and bilgi["a"] == lisans.anahtar_ozeti(ANAHTAR2) and d._pro


def test_d_belge_yok_ulasilamadi_anahtar_kaydedilir(ortam, monkeypatch):
    app, d, sunucu = ortam
    monkeypatch.setattr(etkinlestirme, "ADRES", KAPALI)
    mesajlar = _mesajlar(d)
    _gir(app, d, ANAHTAR)
    dosya = d._lisans.depo.oku()
    assert dosya.anahtar == ANAHTAR and dosya.belge == "" and not d._pro      # row 88
    assert "lisans.mesaj.ulasilamadi" in mesajlar


def test_e_karar_yokken_gecerli_belge_farkli_anahtar_dosya_ayni(ortam, monkeypatch):
    """Before the first decision a certificate in the file counts as valid: nothing is deleted."""
    from pasteguard.arayuz import lisans_denetcisi
    app, d, sunucu = ortam
    _pro_ol(app, d)
    once = _baytlar(d)
    monkeypatch.setattr(etkinlestirme, "ADRES", KAPALI)
    isci = lisans_denetcisi._Isci(d._lisans.depo)              # a fresh worker: no decision yet
    assert isci.karar is None
    isci.anahtar_gir(ANAHTAR2)                                 # called directly, synchronously
    assert _baytlar(d) == once


def test_f_isci_mesgulken_anahtar_yok_sayilmaz(ortam, monkeypatch):
    app, d, sunucu = ortam
    birak = threading.Event()
    istenen = []

    def yavas(anahtar, makine, adres=None):
        istenen.append(anahtar)
        if len(istenen) == 1:
            birak.wait(20)                                     # the first request keeps the worker busy
        return etkinlestirme.Cevap(ulasilamadi=True)
    monkeypatch.setattr(etkinlestirme, "etkinlestir", yavas)
    d._lisans.anahtar_gir(ANAHTAR)
    assert _bekle(app, lambda: istenen == [ANAHTAR], 10)
    d._lisans.anahtar_gir(ANAHTAR2)                            # entered while busy
    app.processEvents()
    birak.set()
    assert _bekle(app, lambda: _bosta(d) and len(istenen) == 2, 20)
    assert istenen == [ANAHTAR, ANAHTAR2]
    assert d._lisans.depo.oku().anahtar == ANAHTAR2


def test_gecersiz_anahtar_hicbir_sey_yazmaz(ortam):
    app, d, sunucu = ortam
    _pro_ol(app, d)
    once = _baytlar(d)
    mesajlar = _mesajlar(d)
    _gir(app, d, ANAHTAR[:-2] + ("A" if ANAHTAR[-2] != "A" else "B") + ANAHTAR[-1])
    assert _baytlar(d) == once and "lisans.mesaj.gecersiz" in mesajlar
    assert d._lisans.durum().durum is Durum.PRO


def test_karar_gelene_kadar_pro_kapali_ucretsiz_beklemez(tmp_path, monkeypatch, caplog):
    """5.2: the first decision is held back on the worker. Meanwhile Pro is off and the status reads
    "Checking license" (no window), a free alert still appears at once; when the decision arrives the UI is
    updated exactly once."""
    import logging
    import winreg

    from PySide6.QtWidgets import QApplication

    from pasteguard import ceviri
    from pasteguard.arayuz import tepsi
    from pasteguard.lisans_istemcisi import urun_ayari
    from pasteguard.sistem import derleme, makine
    from pasteguard.sistem.lisans_deposu import LisansDeposu
    from pasteguard.sistem.pencere import OnPlan
    from tests.test_lisans_akisi import TEST_SAAT, URUN_ACIK

    app = QApplication.instance() or QApplication([])
    ceviri.yukle("tr")
    monkeypatch.setattr(urun_ayari, "URUN", URUN_ACIK)
    monkeypatch.setattr(derleme, "derlenmis", lambda: True)
    monkeypatch.setattr(LisansDeposu, "butunluk_tamam", lambda self: True)
    monkeypatch.setattr(makine, "_SAAT", TEST_SAAT)
    monkeypatch.setattr(tepsi, "on_plan", lambda: OnPlan(r"C:\x\Code.exe", "x", 0))
    kapi = threading.Event()
    asil = LisansDeposu.durum
    monkeypatch.setattr(LisansDeposu, "durum", lambda self, simdi=None: (kapi.wait(30), asil(self, simdi))[1])
    caplog.set_level(logging.INFO)
    d = tepsi.Denetci(tmp_path)
    gelen = []
    d._lisans.degisti.connect(lambda s, m: gelen.append(s.durum))
    try:
        d._ayarlari_ac()
        p = d._pencere
        p.move(-4000, -4000)
        assert d._lisans.durum() is None and not d._pro and not d._lisans.pro_mu()
        assert p._surum.text() == ceviri.D("lisans.denetleniyor") == p._lisans_durum.text()
        d._her_yerde_degisti(True)
        d._pano.setText("kart 4111 1111 1111 1111")          # a free feature, decision still pending
        assert _bekle(app, lambda: d._kart.uyari_acik(), 10)
        assert d._lisans.durum() is None and gelen == []
        kapi.set()
        assert _bekle(app, lambda: d._lisans.bosta() and gelen, 15)
        for _ in range(20):
            app.processEvents()
        assert gelen == [Durum.UCRETSIZ]                      # updated exactly once
        assert ceviri.D("ayarlar.surum.ucretsiz") in p._surum.text()
        satirlar = [k.getMessage() for k in caplog.records if k.getMessage().startswith("license: ")]
        assert satirlar == ["license: ucretsiz"]
    finally:
        kapi.set()
        d._adres.kapat()
        if d._pencere is not None:
            d._pencere.close()
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_SAAT)
        except FileNotFoundError:
            pass
