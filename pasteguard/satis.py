"""Price shown in the program (Pro page, proje-baslama-talimatlari.md 5.16.3/5.16.4a). The only place a price
is written in code; it must equal satis/surumler.md (tests/test_satis.py). Payment never happens in the
program: "Get Pro" opens the website (Paddle.js there).

The launch price shows only while LANSMAN_BITIS is set and not past: the date is written when sales open
(decision 2026-09-29: launch = first 3 months of sales)."""

from datetime import date

PARA = "USD"
BILGISAYAR = 3                 # computers per personal key (lisans-standardi: 3 devices)
FIYAT = 19.99                  # personal Pro, one-time
LANSMAN_FIYATI = 14.99
LANSMAN_BITIS = None           # date(YYYY, M, D) when sales open + 3 months; None = no launch price shown
EKIP_SATISTA = False           # team package decided, not sold yet: the license server needs koltuk=10 first
EKIP_BILGISAYAR = 10           # team package: one key, koltuk = 10
EKIP_FIYATI = 59.00
EKIP_LANSMAN_FIYATI = 44.99


def lansmanda(bugun=None):
    return LANSMAN_BITIS is not None and (bugun or date.today()) <= LANSMAN_BITIS


def gecerli(bugun=None):
    """(personal price, team price, launch end date or None) valid today."""
    if lansmanda(bugun):
        return LANSMAN_FIYATI, EKIP_LANSMAN_FIYATI, LANSMAN_BITIS
    return FIYAT, EKIP_FIYATI, None
