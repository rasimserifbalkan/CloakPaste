"""License flow as in a release build: compiled mode forced, integrity passing, test keys, a
local stand-in for the license server. Qt offscreen: the real clipboard is not touched; the
clock value goes to a test registry key."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import http.server  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import winreg  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtCore import QLocale  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

from pasteguard import ceviri, satis  # noqa: E402
from pasteguard.ozellikler import Ozellik  # noqa: E402
from pasteguard.arayuz import tepsi  # noqa: E402
from pasteguard.lisans_istemcisi import etkinlestirme, lisans, urun_ayari  # noqa: E402
from pasteguard.lisans_istemcisi.lisans import Durum  # noqa: E402
from pasteguard.sistem import derleme, makine  # noqa: E402
from pasteguard.sistem.lisans_deposu import LisansDeposu  # noqa: E402
from pasteguard.sistem.pencere import OnPlan  # noqa: E402
from tests.lisans_yardimci import cift, ga1, pg1  # noqa: E402

URUN_OZEL, URUN_ACIK = cift()
ETK_OZEL, ETK_ACIK = cift()
ANAHTAR = pg1(URUN_OZEL)
TEST_SAAT = r"Software\Gelkansoft\PasteGuardTest"


class _Sunucu:
    def __init__(self):
        self.mod = "tamam"
        self.saat_farki = 0    # server clock minus this machine's, seconds
        self.istekler = []
        dis = self

        class Isleyici(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                g = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                dis.istekler.append((self.path, g))
                if dis.mod == "tamam":
                    c = {"tamam": True, "belge": ga1(ETK_OZEL, g["anahtar"], g["makine_ozeti"], int(time.time()) + dis.saat_farki),
                         "koltuk": 3, "kullanilan": 1}
                elif dis.mod == "koltuk_dolu":
                    c = {"tamam": False, "sebep": "koltuk_dolu", "koltuk": 3, "kullanilan": 3}
                else:
                    c = {"tamam": False, "sebep": dis.mod}
                ham = json.dumps(c).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(ham)))
                self.end_headers()
                self.wfile.write(ham)

            def log_message(self, *a):
                pass

        self.http = http.server.HTTPServer(("127.0.0.1", 0), Isleyici)
        self.adres = f"http://127.0.0.1:{self.http.server_port}/v1"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ceviri.yukle("tr")
    sunucu = _Sunucu()
    monkeypatch.setattr(urun_ayari, "URUN", URUN_ACIK)
    monkeypatch.setattr(urun_ayari, "ETKINLESTIRME", {1: ETK_ACIK})
    monkeypatch.setattr(derleme, "derlenmis", lambda: True)
    monkeypatch.setattr(LisansDeposu, "butunluk_tamam", lambda self: True)
    monkeypatch.setattr(etkinlestirme, "ADRES", sunucu.adres)
    monkeypatch.setattr(makine, "_SAAT", TEST_SAAT)
    monkeypatch.setattr(tepsi, "on_plan", lambda: OnPlan(r"C:\x\Code.exe", "x", 0))
    d = tepsi.Denetci(tmp_path)
    assert _bekle(app, lambda: d._lisans.durum() is not None and d._lisans.bosta())   # first decision (worker)
    yield app, d, sunucu
    d._adres.kapat()
    if d._pencere is not None:
        d._pencere.close()
    sunucu.http.shutdown()
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_SAAT)
    except FileNotFoundError:
        pass


def _bekle(app, kosul, sn=10):
    son = time.time() + sn
    while time.time() < son:
        app.processEvents()
        if kosul():
            return True
        time.sleep(0.02)
    return False


def test_ucretsizden_pro_ya(ortam):
    app, d, sunucu = ortam
    assert d._lisans.durum().durum is Durum.UCRETSIZ and not d._pro
    assert sunucu.istekler == []                                     # Free never calls out

    # All features are unlocked in Free & Open Source mode without a license.
    d._pano.setText("kart 4111 1111 1111 1111")
    assert _bekle(app, lambda: d._bekleyen is not None)
    d._her_yerde_degisti(True)
    assert d._kart.uyari_acik() and d._kart._maskele_d.isVisibleTo(d._kart) and not d._kart._pro_d.isVisibleTo(d._kart)
    d._maskele()
    assert d._pano.text() == "kart [CARD_1]"
    assert (d._olay_yolu).exists()
    d._ayarlari_ac(4)
    d._pencere.move(-4000, -4000)

    d._lisans.anahtar_gir(urun_ayari.ON_EK + "-1-AAAA")
    assert _bekle(app, lambda: d._pencere._lisans_mesaj.text() == ceviri.D("lisans.mesaj.gecersiz"))
    assert sunucu.istekler == []                                                                 # checked offline
    d._lisans.anahtar_gir(ANAHTAR.lower())
    assert _bekle(app, lambda: d._pro)
    yol, govde = sunucu.istekler[0]
    assert yol == "/v1/etkinlestir" and set(govde) == {"anahtar", "urun", "makine_ozeti"}
    assert d._pencere._lisans_durum.text() == ceviri.D("lisans.durum.pro")
    # 5.16.5: one success line at activation, with the device count
    assert "1/3" in d._pencere._lisans_mesaj.text()

    d._pano.setText("kart 4111 1111 1111 1111")
    assert _bekle(app, lambda: d._kart.uyari_acik() and d._kart._maskele_d.isVisibleTo(d._kart))
    d._maskele()
    assert d._pano.text() == "kart [CARD_1]"


def test_koltuk_dolu_ve_iade(ortam):
    app, d, sunucu = ortam
    sunucu.mod = "koltuk_dolu"
    d._ayarlari_ac()
    d._pencere.move(-4000, -4000)
    d._lisans.anahtar_gir(ANAHTAR)
    assert _bekle(app, lambda: "3/3" in d._pencere._lisans_mesaj.text())
    assert d._lisans.durum().durum is Durum.BEKLIYOR and not d._pro

    sunucu.mod = "iade"
    d._lisans.etkinlestir()
    assert _bekle(app, lambda: d._lisans.durum().durum is Durum.REDDEDILDI)
    assert d._pencere._tekrar_d.isVisibleTo(d._pencere._yigin.widget(4))
    assert d._pencere._lisans_mesaj.text() == ceviri.D("lisans.red.iade")


def test_sunucu_yoksa_bekler_ve_kaldir(ortam, monkeypatch):
    app, d, sunucu = ortam
    monkeypatch.setattr(etkinlestirme, "ADRES", "http://127.0.0.1:1/v1")
    d._ayarlari_ac()
    d._pencere.move(-4000, -4000)
    d._lisans.anahtar_gir(ANAHTAR)
    assert _bekle(app, lambda: d._pencere._lisans_mesaj.text() == ceviri.D("lisans.mesaj.ulasilamadi"))
    assert d._lisans.durum().durum is Durum.BEKLIYOR
    assert d._lisans._zamanlayici.isActive() and d._lisans._zamanlayici.interval() == 15 * 60 * 1000
    d._lisans.kaldir()
    assert _bekle(app, lambda: d._lisans.bosta() and d._lisans.durum().durum is Durum.UCRETSIZ)


def test_ucretsizde_pro_ogeleri_gorunur_ve_rozetli(ortam):
    """All features are unlocked in Free & Open Source mode: menu items and nav buttons have no Pro badge."""
    app, d, _ = ortam
    for eylem in (d._geri_coz_eylem, d._unut_eylem):
        assert eylem.isVisible() and not eylem.isEnabled()
        assert not eylem.text().endswith("\t" + ceviri.D("pro.rozet"))
    d._ayarlari_ac()
    d._pencere.move(-4000, -4000)
    assert not d._pencere._gezinme.button(2)._rozet and not d._pencere._gezinme.button(3)._rozet
    assert ceviri.D("ayarlar.surum.ucretsiz") in d._pencere._surum.text()
    p = d._pencere
    p.sayfa_goster(4)
    assert p._gezinme.button(4).text() == ceviri.D("ayarlar.pro") and p._teklif.isVisibleTo(p)
    metinler = {w.text() for w in p._teklif.findChildren(QLabel)}
    assert {ceviri.D(f"ozellik.{o.value}") for o in Ozellik} <= metinler
    assert any(QLocale().toString(satis.FIYAT, "f", 2) in m for m in metinler)
    assert not p._anahtar_alani.isVisibleTo(p)            # behind "I already have a key"
    p._anahtar_ac()
    assert p._anahtar_alani.isVisibleTo(p)
    p.pro_ayarla(True)
    assert p._gezinme.button(4).text() == ceviri.D("ayarlar.lisans") and not p._teklif.isVisibleTo(p)
    assert not d._pencere._gezinme.button(0)._rozet


def test_gunluge_deger_yazilmaz(ortam, tmp_path):
    """Log leak test (proje-baslama-talimatlari.md 5.6 / 11.1, [M]): through a whole tray session -
    alert, activation, masking, undo - the rotating log gets event names and counts only."""
    from pasteguard import gunluk

    app, d, sunucu = ortam
    log = tmp_path / "gunluk" / "uygulama.log"
    isleyici = gunluk.kur(log)
    degerler = ["jane.doe@acme.test", "4111 1111 1111 1111", "4111111111111111",
                "DE89 3704 0044 0532 0130 00", "sk-ant-api03-EXAMPLEEXAMPLEEXAMPLEEXAMPLE", ANAHTAR]
    metin = "musteri jane.doe@acme.test kart 4111 1111 1111 1111 IBAN DE89 3704 0044 0532 0130 00 " \
            "key sk-ant-api03-EXAMPLEEXAMPLEEXAMPLEEXAMPLE"
    try:
        d._her_yerde_degisti(True)
        d._pano.setText(metin)
        assert _bekle(app, lambda: d._kart.uyari_acik())
        d._lisans.anahtar_gir(ANAHTAR)
        assert _bekle(app, lambda: d._pro)
        d._pano.setText(metin + " ")
        assert _bekle(app, lambda: d._kart.uyari_acik() and d._kart._maskele_d.isVisibleTo(d._kart))
        d._maskele()
        d._geri_al()
    finally:
        isleyici.flush()
        gunluk.birak(isleyici)
    yazilan = log.read_text(encoding="utf-8")
    assert "license:" in yazilan                     # the log is really written
    for deger in degerler:
        assert deger not in yazilan, deger
    assert "4111" not in yazilan and "acme.test" not in yazilan and "sk-ant" not in yazilan


def test_pro_bitince_veri_kalir_ve_geri_doner(ortam):
    """urun-standardi B.1 rule 8: when the license goes, custom terms and the activity history are
    kept (read-only, unused); when it comes back they work again, unchanged. Also the fixed tray line
    (5.14.2): "Get Pro" in Free, "License: Pro" in Pro."""
    app, d, sunucu = ortam
    assert d._pro_eylem.text() == ceviri.D("menu.pro_al")
    d._lisans.anahtar_gir(ANAHTAR)
    assert _bekle(app, lambda: d._pro)
    assert d._pro_eylem.text() == ceviri.D("menu.lisans_pro")
    d._sozluk_degisti(["Proje Kartal"])
    d._her_yerde_degisti(True)
    d._pano.setText("rapor: Proje Kartal toplantisi")
    assert _bekle(app, lambda: d._bekleyen is not None and any(b.tur == "ozel" for b in d._bekleyen[1]))
    d._maskele()
    olaylar_once = d._olay_yolu.read_text(encoding="utf-8")
    assert olaylar_once

    d._lisans.kaldir()                                         # Pro ends; features stay unlocked
    assert _bekle(app, lambda: not d._pro)
    assert d._pro_eylem.text() == ceviri.D("menu.pro_al")
    assert json.loads(d._ayar_yolu.read_text(encoding="utf-8"))["sozluk"] == ["Proje Kartal"]   # kept
    assert d._olay_yolu.read_text(encoding="utf-8") == olaylar_once                             # kept
    d._pano.setText("rapor: Proje Kartal toplantisi yeniden")
    assert _bekle(app, lambda: d._bekleyen is not None and any(b.tur == "ozel" for b in d._bekleyen[1]))
    d._ayarlari_ac(2)
    d._pencere.move(-4000, -4000)
    assert not d._pencere._sozluk.isReadOnly() and d._pencere._sozluk.toPlainText() == "Proje Kartal"

    d._lisans.anahtar_gir(ANAHTAR)                             # Pro back: same data, working again
    assert _bekle(app, lambda: d._pro)
    assert not d._pencere._sozluk.isReadOnly() and d._pencere._sozluk.toPlainText() == "Proje Kartal"
    d._pano.setText("rapor: Proje Kartal toplantisi bir kez daha")
    assert _bekle(app, lambda: d._bekleyen is not None and any(b.tur == "ozel" for b in d._bekleyen[1]))
    assert d._olay_yolu.read_text(encoding="utf-8").startswith(olaylar_once)


def test_saat_ileri_kacip_duzelince_yenileme_son_zamani_v_yapar(ortam):
    """etkinlestirme-protokolu.md 5 and 8: the clock ran ahead once (both stores of son_zaman are past
    the certificate's b), then was corrected; a successful renewal opens Pro again and both stores
    hold v (the signed server time), not the old, larger value."""
    app, d, sunucu = ortam
    d._lisans.anahtar_gir(ANAHTAR)
    assert _bekle(app, lambda: d._pro)
    depo = d._lisans.depo
    ileri = int(time.time()) + 400 * 86400                      # beyond b (v + 60 days)
    dosya = depo.oku()
    dosya.son_zaman = ileri
    depo.yaz(dosya)
    makine.son_zaman_yaz(ileri)
    assert depo.durum().durum is Durum.SURESI_DOLDU              # stuck: etkin_zaman >= b (read from the file)

    istek = len(sunucu.istekler)
    sunucu.saat_farki = 30          # v slightly ahead: nothing moves son_zaman on after the reset
    d._lisans.etkinlestir()                                     # renewal, server answers with a fresh v
    assert _bekle(app, lambda: len(sunucu.istekler) > istek and d._lisans.bosta())
    assert d._lisans.durum().durum is Durum.PRO and d._pro
    kayit = json.loads(depo.yol.read_text(encoding="utf-8"))
    v = lisans.belge_coz(kayit["belge"], {1: ETK_ACIK})["v"]
    assert v < ileri
    assert kayit["son_zaman"] == v and makine.son_zaman_oku() == v

