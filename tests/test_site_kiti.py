"""The site kit's Free/Pro table says exactly what ozellikler.py does, and the marketing texts carry
no unverified statistics (urunduzeltme2 item 4)."""

import re
from pathlib import Path

import pytest

from pasteguard.ozellikler import PRO_GEREKIR, Ozellik

METINLER = Path(__file__).resolve().parents[1] / "site-bilgileri" / "metinler"

# Table rows in order (both languages use the same order) -> the features each row promises.
SATIRLAR = [
    {Ozellik.TESPIT, Ozellik.UYARI},
    {Ozellik.HEDEF_TESPITI},
    {Ozellik.AYARLAR},
    {Ozellik.MASKELE, Ozellik.GERI_COZ, Ozellik.GERI_AL},
    {Ozellik.SOZLUK},
    {Ozellik.OLAY_GECMISI},
    {Ozellik.MCP},
]


def _ozellik_satirlari(dosya):
    """Rows of the Free/Pro table whose cells are only ✔ or —: the feature rows."""
    satirlar = []
    for satir in dosya.read_text(encoding="utf-8").splitlines():
        hucre = [h.strip() for h in satir.strip().strip("|").split("|")]
        if len(hucre) == 3 and {hucre[1], hucre[2]} <= {"✔", "—"}:
            satirlar.append((hucre[0], hucre[1] == "✔", hucre[2] == "✔"))
    return satirlar


def test_her_ozellik_tabloda_bir_kez():
    hepsi = [o for s in SATIRLAR for o in s]
    assert sorted(hepsi, key=lambda o: o.value) == sorted(Ozellik, key=lambda o: o.value)


@pytest.mark.parametrize("ad", ["urun-tr.md", "urun-en.md"])
def test_ucretsiz_pro_tablosu_ozelliklerle_ayni(ad):
    satirlar = _ozellik_satirlari(METINLER / ad)
    assert len(satirlar) == len(SATIRLAR), satirlar
    for (metin, ucretsiz, pro), ozellikler in zip(satirlar, SATIRLAR):
        assert pro, metin   # Pro has everything
        assert all(not PRO_GEREKIR[o] for o in ozellikler), metin
        # a row never mixes Free and Pro features
        assert len({PRO_GEREKIR[o] for o in ozellikler}) == 1, metin


@pytest.mark.parametrize("dosya", sorted(METINLER.glob("*.md")), ids=lambda p: p.name)
def test_dogrulanmamis_istatistik_yok(dosya):
    metin = dosya.read_text(encoding="utf-8")
    assert not re.search(r"LayerX|Cyberhaven|Samsung", metin, re.I)
