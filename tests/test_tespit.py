import time

import pytest

from pasteguard.cekirdek.tespit import tespit
from tests.ornekler import NEGATIF, POZITIF


@pytest.mark.parametrize("metin,tur,deger", POZITIF)
def test_pozitif(metin, tur, deger):
    bulgular = tespit(metin)
    assert [(b.tur, metin[b.bas:b.son]) for b in bulgular] == [(tur, deger)]


@pytest.mark.parametrize("metin", NEGATIF)
def test_negatif(metin):
    assert [(b.tur, metin[b.bas:b.son]) for b in tespit(metin)] == []


def test_karisik_metin_cakisma_yok():
    metin = " ".join(m for m, _, _ in POZITIF) + " " + " ".join(NEGATIF)
    bulgular = tespit(metin)
    assert len(bulgular) == len(POZITIF)
    for once, sonra in zip(bulgular, bulgular[1:]):
        assert once.son <= sonra.bas


def test_bulgu_deger_tasimaz():
    b = tespit("TCKN 10000000146")[0]
    assert "10000000146" not in repr(b)


def test_bir_mb_suresi():
    parca = " ".join(m for m, _, _ in POZITIF) + " " + " ".join(NEGATIF) + "\n"
    metin = (parca * (1_000_000 // len(parca) + 1))[:1_000_000]
    bas = time.perf_counter()
    tespit(metin)
    sure = time.perf_counter() - bas
    print(f"1 MB: {sure * 1000:.0f} ms")
    assert sure < 5
