from datetime import datetime, timedelta

import pytest

from pasteguard.cekirdek import olaylar
from pasteguard.cekirdek.tespit import tespit
from tests.ornekler import POZITIF


def test_yaz_oku_yeni_once(tmp_path):
    yol = tmp_path / "olaylar.jsonl"
    olaylar.yaz(yol, "uyari", "claude", {"eposta": 2})
    olaylar.yaz(yol, "maskele", "claude", {"eposta": 2})
    k = olaylar.oku(yol)
    assert [x["olay"] for x in k] == ["maskele", "uyari"]
    assert k[1]["turler"] == {"eposta": 2}


def test_bilinmeyen_olay(tmp_path):
    with pytest.raises(ValueError):
        olaylar.yaz(tmp_path / "o.jsonl", "silindi")


def test_bozuk_satir_atlanir(tmp_path):
    yol = tmp_path / "olaylar.jsonl"
    olaylar.yaz(yol, "uyari")
    with yol.open("a", encoding="utf-8") as f:
        f.write("{yarim\n")
    assert len(olaylar.oku(yol)) == 1


def test_kirpma(tmp_path, monkeypatch):
    monkeypatch.setattr(olaylar, "AZAMI_BAYT", 2000)
    yol = tmp_path / "olaylar.jsonl"
    for _ in range(100):
        olaylar.yaz(yol, "uyari", "claude", {"eposta": 1})
    assert yol.stat().st_size <= 2000
    assert olaylar.oku(yol)


def test_ozet(tmp_path):
    yol = tmp_path / "olaylar.jsonl"
    simdi = datetime(2026, 9, 26, 12)
    olaylar.yaz(yol, "uyari", "claude", {"eposta": 2}, zaman=simdi - timedelta(days=10))
    olaylar.yaz(yol, "uyari", "claude", {"eposta": 1, "iban": 1}, zaman=simdi)
    olaylar.yaz(yol, "maskele", "claude", {"eposta": 1, "iban": 1}, zaman=simdi)
    sayac, turler = olaylar.ozet(olaylar.oku(yol), simdi - timedelta(days=7))
    assert sayac["uyari"] == 1 and sayac["maskele"] == 1
    assert turler == {"eposta": 1, "iban": 1}


def test_dosyada_deger_yok(tmp_path):
    yol = tmp_path / "olaylar.jsonl"
    for metin, _, _ in POZITIF:
        bulgular = tespit(metin)
        sayilar = {}
        for b in bulgular:
            sayilar[b.tur] = sayilar.get(b.tur, 0) + 1
        olaylar.yaz(yol, "uyari", "chatgpt", sayilar)
    icerik = yol.read_text(encoding="utf-8")
    for _, _, deger in POZITIF:
        assert deger not in icerik
