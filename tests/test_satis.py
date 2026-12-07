"""The price in the program equals the approved decision in satis/surumler.md; the launch price only
shows while its end date is set and not past."""

from datetime import date
from pathlib import Path

from pasteguard import satis

SURUMLER = (Path(__file__).resolve().parents[1] / "satis" / "surumler.md").read_text(encoding="utf-8")


def _tr(sayi):
    return f"{sayi:.2f}".replace(".", ",")


def test_fiyatlar_surumler_ile_ayni():
    for sayi in (satis.FIYAT, satis.LANSMAN_FIYATI, satis.EKIP_FIYATI, satis.EKIP_LANSMAN_FIYATI):
        metin = _tr(sayi) if sayi % 1 else str(int(sayi))
        assert metin in SURUMLER, metin
    assert f"{satis.BILGISAYAR} bilgisayar" in SURUMLER and f"{satis.EKIP_BILGISAYAR} bilgisayar" in SURUMLER


def test_lansman_yalniz_tarih_yazilinca(monkeypatch):
    monkeypatch.setattr(satis, "LANSMAN_BITIS", None)
    assert satis.gecerli(date(2026, 10, 1)) == (satis.FIYAT, satis.EKIP_FIYATI, None)
    monkeypatch.setattr(satis, "LANSMAN_BITIS", date(2027, 1, 1))
    assert satis.gecerli(date(2026, 12, 31)) == (satis.LANSMAN_FIYATI, satis.EKIP_LANSMAN_FIYATI, date(2027, 1, 1))
    assert satis.gecerli(date(2027, 1, 2))[0] == satis.FIYAT   # ends by itself, no countdown
