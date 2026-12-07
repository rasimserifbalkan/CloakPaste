import time

import pytest

from pasteguard.cekirdek.desenler import kurallari_kur, sozluk_kurali
from pasteguard.cekirdek.maskele import maskele
from pasteguard.cekirdek.tespit import tespit


def _bul(metin, terimler):
    return [(b.tur, metin[b.bas:b.son]) for b in tespit(metin, kurallari_kur(sozluk=terimler))]


@pytest.mark.parametrize("metin,beklenen", [
    ("Acme ile toplantı", ["Acme"]),
    ("ACME'nin teklifi", ["ACME"]),
    ("Acmeler ve xacme", []),
    ("Proje  Kartal\nbaşladı", ["Proje  Kartal"]),
    ("proje kartal", ["proje kartal"]),
    ("İSTANBUL şubesi", ["İSTANBUL"]),
    ("C++ Projesi bitti", ["C++ Projesi"]),
    ("Acme Holding A.Ş. ile", ["Acme Holding"]),   # longer term wins over "Acme"
])
def test_sozluk(metin, beklenen):
    terimler = ["Acme", "Acme Holding", "Proje Kartal", "istanbul", "C++ Projesi"]
    assert [d for t, d in _bul(metin, terimler) if t == "ozel"] == beklenen


def test_bos_sozluk_kural_yok():
    assert sozluk_kurali([]) is None


def test_kapali_tur_bulunmaz():
    metin = "a@firma.com ve Acme"
    kurallar = kurallari_kur(kapali_turler=["eposta"], sozluk=["Acme"])
    assert [b.tur for b in tespit(metin, kurallar)] == ["ozel"]
    kurallar = kurallari_kur(kapali_turler=["ozel"], sozluk=["Acme"])
    assert [b.tur for b in tespit(metin, kurallar)] == ["eposta"]


def test_yer_tutucu_term():
    metin = "Acme ve acme"
    maskeli, eslesme = maskele(metin, tespit(metin, kurallari_kur(sozluk=["Acme"])))
    # Different spelling = different value, so each keeps its own placeholder for restore.
    assert maskeli == "[TERM_1] ve [TERM_2]"


def test_500_terim_1_mb_suresi():
    terimler = [f"Musteri{i:03d} Ltd" for i in range(500)]
    kural = sozluk_kurali(terimler)
    metin = ("Lorem ipsum dolor sit amet, Musteri042 Ltd consectetur adipiscing elit. " * 14000)[:1_000_000]
    bas = time.perf_counter()
    n = sum(1 for _ in kural.bul(metin))
    sure = time.perf_counter() - bas
    print(f"500 terim, 1 MB: {sure * 1000:.0f} ms, {n} eslesme")
    assert n > 0 and sure < 5
