"""Tests of the shared Gelkansoft license client (lisans_istemcisi/: ed25519.py, lisans.py,
etkinlestirme.py). Product-independent: every product value comes from urun_ayari, so this file
can move to gelkansoft.com koruma/istemci/testler/ unchanged (urunduzeltme2 item 1).

Test-only issuer: tests/lisans_yardimci.py (throwaway key pairs, `cryptography`).
"""

import hashlib
import http.server
import importlib
import json
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

from pasteguard.lisans_istemcisi import etkinlestirme, lisans, urun_ayari
from pasteguard.lisans_istemcisi.ed25519 import dogrula, sha512
from pasteguard.lisans_istemcisi.lisans import Anahtarlar, Durum, LisansDosyasi, durum_hesapla
from tests.lisans_yardimci import cift, ga1, pg1

PAKET = Path(__file__).resolve().parent.parent / "pasteguard" / "lisans_istemcisi"
ORTAK = ("__init__.py", "ed25519.py", "lisans.py", "etkinlestirme.py")
ON_EK = urun_ayari.ON_EK
BASKA_ON_EK = "ZZ" if ON_EK != "ZZ" else "YY"
GUN = 86400
T0 = 1_790_000_000
MAKINE = lisans.makine_ozeti("1B2C3D4E-AAAA-BBBB-CCCC-1234567890AB")
URUN_OZEL, URUN_ACIK = cift()
ETK_OZEL, ETK_ACIK = cift()
ANAHTARLAR = Anahtarlar(urun=URUN_ACIK, etkinlestirme={1: ETK_ACIK})
ANAHTAR = pg1(URUN_OZEL)


# == shared files carry nothing product-specific ======================================

@pytest.mark.parametrize("dosya", ORTAK)
def test_ortak_dosyada_urune_ozgu_satir_yok(dosya):
    metin = (PAKET / dosya).read_text(encoding="utf-8")
    yasaklar = [r"pasteguard", r"PasteGuard", rf'"{ON_EK}"', rf"\b{ON_EK}-1\b", r"\bURUN_KODU\s*=",
                r"\bSITE_KODU\s*=", r"\bON_EK\s*=", r"from \.\.", r"import \.\."]
    for yasak in yasaklar:
        assert not re.search(yasak, metin), (dosya, yasak)


BASKA_AYAR = '''from pathlib import Path
SITE_KODU = "baska-urun"
URUN_KODU = 99
ON_EK = "BU"
KABUL_EDILEN_HAT = 1
URUN = None
ETKINLESTIRME = {}
DERLEME = {}
LISANS_DOSYASI = Path("lisans.json")
'''


def test_baska_urune_yalniz_urun_ayari_degisince_tasinir(tmp_path, monkeypatch):
    paket = tmp_path / "baska_istemci"
    paket.mkdir()
    for dosya in ORTAK:
        shutil.copy(PAKET / dosya, paket / dosya)
    (paket / "urun_ayari.py").write_text(BASKA_AYAR, encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    b_lisans = importlib.import_module("baska_istemci.lisans")
    b_etkin = importlib.import_module("baska_istemci.etkinlestirme")
    try:
        ozel, acik = cift()
        anahtar = pg1(ozel, urun=99, on_ek="BU")
        assert b_lisans.anahtar_coz(anahtar, acik)["lisans_no"] == 42
        assert b_lisans.anahtar_coz(pg1(ozel), acik) is None               # this product's key refused
        assert b_lisans.makine_ozeti("guid") != lisans.makine_ozeti("guid")  # salted per product
        with _sunucu() as s:
            b_etkin.etkinlestir(anahtar, "f" * 64, s.adres)
        assert s.istekler[0][1] == {"anahtar": anahtar, "urun": "baska-urun", "makine_ozeti": "f" * 64}
    finally:
        for ad in [m for m in sys.modules if m.startswith("baska_istemci")]:
            del sys.modules[ad]


# == ed25519.py ========================================================================

# RFC 8032 section 7.1, TEST 1 (empty message) and TEST 2 (one byte).
RFC = [
    ("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
    ("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
]


def test_sha512_hashlib_ile_ayni():
    for n in list(range(0, 300)) + [1000, 4096]:
        veri = os.urandom(n)
        assert sha512(veri) == hashlib.sha512(veri).digest(), n


def test_rfc8032_vektorleri():
    for acik, mesaj, imza in RFC:
        assert dogrula(bytes.fromhex(acik), bytes.fromhex(mesaj), bytes.fromhex(imza))


def test_cryptography_ile_capraz():
    for _ in range(20):
        ozel = Ed25519PrivateKey.generate()
        acik = ozel.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        mesaj = os.urandom(os.urandom(1)[0])
        imza = ozel.sign(mesaj)
        assert dogrula(acik, mesaj, imza)
        assert not dogrula(acik, mesaj + b"x", imza)
        bozuk = bytearray(imza)
        bozuk[5] ^= 1
        assert not dogrula(acik, mesaj, bytes(bozuk))


def test_bozuk_girdi_istisna_atmaz():
    acik, _, imza = (bytes.fromhex(x) for x in RFC[0])
    assert not dogrula(acik[:31], b"", imza)
    assert not dogrula(acik, b"", imza[:63])
    assert not dogrula(b"\xff" * 32, b"", imza)          # not a curve point
    assert not dogrula(acik, b"", imza[:32] + (2 ** 253).to_bytes(32, "little"))  # s >= L


def test_ed25519_sure():
    acik, mesaj, imza = (bytes.fromhex(x) for x in RFC[1])
    bas = time.perf_counter()
    for _ in range(10):
        dogrula(acik, mesaj, imza)
    assert (time.perf_counter() - bas) / 10 < 0.5


# == lisans.py: key ======================================================================

def test_anahtar_gecerli_ve_bosluk_duyarsiz():
    k = lisans.anahtar_coz(ANAHTAR, URUN_ACIK)
    assert k["lisans_no"] == 42 and k["koltuk"] == 3
    gruplu = " ".join(ANAHTAR[i:i + 5] for i in range(0, len(ANAHTAR), 5)).lower()
    assert lisans.anahtar_coz(gruplu, URUN_ACIK) == k
    satirli = "\n".join(ANAHTAR[i:i + 20] for i in range(0, len(ANAHTAR), 20)) + "\t"
    assert lisans.anahtar_coz(satirli, URUN_ACIK) == k                     # split over lines


@pytest.mark.parametrize("bozuk", [
    ANAHTAR[:-2] + ("A" if ANAHTAR[-2] != "A" else "B") + ANAHTAR[-1],   # tampered
    f"{BASKA_ON_EK}-1-" + ANAHTAR[len(ON_EK) + 3:],                     # other product prefix
    ANAHTAR.replace(f"{ON_EK}-1-", f"{ON_EK}-2-"),
    f"{ON_EK}-1-%%%%",
    "",
])
def test_anahtar_reddedilir(bozuk):
    assert lisans.anahtar_coz(bozuk, URUN_ACIK) is None


def test_baska_urunun_govdesi_ve_hat_reddedilir():
    assert lisans.anahtar_coz(pg1(URUN_OZEL, urun=urun_ayari.URUN_KODU + 1), URUN_ACIK) is None
    assert lisans.anahtar_coz(pg1(URUN_OZEL, hat=urun_ayari.KABUL_EDILEN_HAT + 1), URUN_ACIK) is None
    _, baska_acik = cift()
    assert lisans.anahtar_coz(ANAHTAR, baska_acik) is None


SUNUCU = Path(r"D:\Projects\gelkansoft.com")


@pytest.mark.skipif(not (SUNUCU / "lisansserver" / "ortak" / "anahtar.py").exists(), reason="server repo absent")
def test_sunucunun_urettigi_anahtar_kabul_edilir(monkeypatch):
    """Byte compatibility with lisansserver/ortak/anahtar.py (this product added in memory)."""
    monkeypatch.syspath_prepend(str(SUNUCU))
    sunucu = importlib.import_module("lisansserver.ortak.anahtar")
    monkeypatch.setitem(sunucu.URUNLER, urun_ayari.URUN_KODU, ON_EK)
    monkeypatch.setitem(sunucu.ON_EKLER, ON_EK, urun_ayari.URUN_KODU)
    ham_ozel = URUN_OZEL.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    uretilen = sunucu.uret(ham_ozel, urun_ayari.URUN_KODU, 7, koltuk=3)
    assert lisans.anahtar_coz(uretilen, URUN_ACIK)["lisans_no"] == 7
    assert sunucu.coz(uretilen, URUN_ACIK)["lisans_no"] == 7
    sys.modules.pop("lisansserver.ortak.anahtar", None)


# == lisans.py: certificate and state (protocol section 5) ===============================

def _durum(dosya, simdi=T0, derlenmis=True, butunluk=True, anahtarlar=ANAHTARLAR):
    return durum_hesapla(dosya, MAKINE, simdi, anahtarlar, derlenmis, butunluk)


def _pro_dosya(v=T0, **kw):
    return LisansDosyasi(anahtar=ANAHTAR, belge=ga1(ETK_OZEL, ANAHTAR, MAKINE, v, **kw))


def test_makine_ozeti_ham_guid_icermez():
    assert len(MAKINE) == 64 and "1b2c3d4e" not in MAKINE
    assert lisans.makine_ozeti(" 1b2c3d4e-aaaa-bbbb-cccc-1234567890ab ") == MAKINE


def test_durumlar():
    assert _durum(LisansDosyasi()).durum is Durum.UCRETSIZ
    assert _durum(LisansDosyasi(), derlenmis=False).durum is Durum.GELISTIRICI
    assert _durum(_pro_dosya(), butunluk=False).durum is Durum.BUTUNLUK_BOZUK
    assert _durum(_pro_dosya(), anahtarlar=Anahtarlar(None, {})).durum is Durum.YAPILANDIRILMAMIS
    assert _durum(LisansDosyasi(anahtar=f"{ON_EK}-1-AAAA")).durum is Durum.ANAHTAR_GECERSIZ
    assert _durum(LisansDosyasi(anahtar=ANAHTAR)).durum is Durum.BEKLIYOR
    assert _durum(LisansDosyasi(anahtar=ANAHTAR, red="iade")).durum is Durum.REDDEDILDI
    assert durum_hesapla(_pro_dosya(), None, T0, ANAHTARLAR, True, True).durum is Durum.MAKINE_OKUNAMADI
    s = _durum(_pro_dosya())
    assert s.durum is Durum.PRO and not s.yenile and s.bitis == T0 + 60 * GUN and s.koltuk == 3
    assert _durum(_pro_dosya(), simdi=T0 + 30 * GUN).yenile               # renewal due
    assert _durum(_pro_dosya(), simdi=T0 + 60 * GUN).durum is Durum.SURESI_DOLDU


def test_belge_baska_makinede_gecmez():
    dosya = LisansDosyasi(anahtar=ANAHTAR, belge=ga1(ETK_OZEL, ANAHTAR, lisans.makine_ozeti("baska"), T0))
    assert _durum(dosya).durum is Durum.BEKLIYOR


def test_belge_kurcalanmis_ya_da_yanlis():
    dosya = _pro_dosya()
    dosya.belge = dosya.belge[:-3] + ("A" if dosya.belge[-3] != "A" else "B") + dosya.belge[-2:]
    assert _durum(dosya).durum is Durum.BEKLIYOR
    baska_ozel, _ = cift()
    assert _durum(LisansDosyasi(anahtar=ANAHTAR, belge=ga1(baska_ozel, ANAHTAR, MAKINE, T0))).durum is Durum.BEKLIYOR
    assert _durum(_pro_dosya(k=2)).durum is Durum.BEKLIYOR                  # k names another key
    assert _durum(_pro_dosya(u="baska-urun")).durum is Durum.BEKLIYOR
    baska_anahtar = LisansDosyasi(anahtar=pg1(URUN_OZEL, lisans_no=43), belge=_pro_dosya().belge)
    assert _durum(baska_anahtar).durum is Durum.BEKLIYOR


def test_saati_geri_almak_belgeyi_uzatmaz():
    dosya = _pro_dosya()
    ileri = _durum(dosya, simdi=T0 + 61 * GUN)
    assert ileri.durum is Durum.SURESI_DOLDU
    dosya.son_zaman = ileri.son_zaman
    geri = _durum(dosya, simdi=T0 + GUN)                                     # clock wound back
    assert geri.durum is Durum.SURESI_DOLDU and geri.son_zaman == T0 + 61 * GUN


def test_lisans_dosyasi_gidis_donus_ve_bozuk():
    d = LisansDosyasi(anahtar=ANAHTAR, belge="GA-1-X-Y", son_zaman=5, red="iptal")
    assert LisansDosyasi.coz(d.metin()) == d
    assert LisansDosyasi.coz("{bozuk") == LisansDosyasi()
    assert LisansDosyasi.coz('{"anahtar": 5, "son_zaman": "x"}') == LisansDosyasi()


# == etkinlestirme.py ====================================================================

class _sunucu:
    """Local stand-in for api.gelkansoft.com; records request bodies."""

    def __init__(self):
        self.cevap = (200, {})
        self.istekler = []
        self.kimlikler = []

    def __enter__(self):
        dis = self

        class Isleyici(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                dis.istekler.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                dis.kimlikler.append(self.headers.get("User-Agent"))
                kod, govde = dis.cevap
                ham = govde if isinstance(govde, bytes) else json.dumps(govde).encode()
                self.send_response(kod)
                self.send_header("Content-Length", str(len(ham)))
                self.end_headers()
                self.wfile.write(ham)

            def log_message(self, *a):
                pass

        self.http = http.server.HTTPServer(("127.0.0.1", 0), Isleyici)
        self.adres = f"http://127.0.0.1:{self.http.server_port}/v1"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.http.shutdown()


KEY = f"{ON_EK}-1-ABC"


def test_istek_yalniz_uc_alan():
    with _sunucu() as s:
        s.cevap = (200, {"tamam": True, "belge": "GA-1-X-Y", "koltuk": 3, "kullanilan": 1})
        c = etkinlestirme.etkinlestir(KEY, "f" * 64, s.adres)
    assert c == etkinlestirme.Cevap(belge="GA-1-X-Y", koltuk=3, kullanilan=1, http_kodu=200)
    yol, govde = s.istekler[0]
    assert yol == "/v1/etkinlestir"
    assert govde == {"anahtar": KEY, "urun": urun_ayari.SITE_KODU, "makine_ozeti": "f" * 64}
    # 1.1.1: a fixed product-neutral User-Agent (without one Cloudflare answered 403 / 1010); no version,
    # product or machine in it: the body is the only data sent
    assert s.kimlikler == [etkinlestirme.KIMLIK] and etkinlestirme.KIMLIK == "Gelkansoft-lisans/1"


@pytest.mark.parametrize("cevap,beklenen", [
    ((200, {"tamam": False, "sebep": "koltuk_dolu", "koltuk": 3, "kullanilan": 3}),
     etkinlestirme.Cevap(sebep="koltuk_dolu", koltuk=3, kullanilan=3, http_kodu=200)),
    ((200, {"tamam": False, "sebep": "iade"}), etkinlestirme.Cevap(sebep="iade", http_kodu=200)),
    ((200, {"tamam": False, "sebep": "bilinmeyen"}), etkinlestirme.Cevap(ulasilamadi=True, http_kodu=200)),
    ((200, {"tamam": True}), etkinlestirme.Cevap(ulasilamadi=True, http_kodu=200)),        # no certificate
    ((429, {}), etkinlestirme.Cevap(ulasilamadi=True, http_kodu=429)),
    ((422, {}), etkinlestirme.Cevap(ulasilamadi=True, http_kodu=422)),
    ((403, b"error code: 1010"), etkinlestirme.Cevap(ulasilamadi=True, http_kodu=403)),     # Cloudflare bot rule
    ((503, {}), etkinlestirme.Cevap(ulasilamadi=True, http_kodu=503)),
    # not JSON: the shared client reports 0 (as "no usable answer"), not the portal's 200
    ((200, b"<html>captive portal</html>"), etkinlestirme.Cevap(ulasilamadi=True, http_kodu=0)),
])
def test_cevaplar(cevap, beklenen):
    with _sunucu() as s:
        s.cevap = cevap
        assert etkinlestirme.etkinlestir(KEY, "f" * 64, s.adres) == beklenen


def test_sunucu_yok():
    c = etkinlestirme.etkinlestir(KEY, "f" * 64, "http://127.0.0.1:1/v1")
    assert c.ulasilamadi and c.http_kodu == 0


def test_birak():
    with _sunucu() as s:
        s.cevap = (200, {"tamam": True})
        assert etkinlestirme.birak(KEY, "f" * 64, s.adres)
    assert s.istekler[0][0] == "/v1/birak"


def test_uretim_adresi_https():
    assert etkinlestirme.ADRES.startswith("https://")
