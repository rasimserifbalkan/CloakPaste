"""Checksum validators. A digit-only regex match is not a finding until one of these passes."""

# IBAN length per country. Source: SWIFT IBAN Registry (ISO 13616), "IBAN length" column.
IBAN_UZUNLUK = {
    "AD": 24, "AE": 23, "AL": 28, "AT": 20, "AZ": 28, "BA": 20, "BE": 16, "BG": 22,
    "BH": 22, "BR": 29, "BY": 28, "CH": 21, "CR": 22, "CY": 28, "CZ": 24, "DE": 22,
    "DK": 18, "DO": 28, "EE": 20, "EG": 29, "ES": 24, "FI": 18, "FO": 18, "FR": 27,
    "GB": 22, "GE": 22, "GI": 23, "GL": 18, "GR": 27, "GT": 28, "HR": 21, "HU": 28,
    "IE": 22, "IL": 23, "IQ": 23, "IS": 26, "IT": 27, "JO": 30, "KW": 30, "KZ": 20,
    "LB": 28, "LC": 32, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "MC": 27, "MD": 24,
    "ME": 22, "MK": 19, "MR": 27, "MT": 31, "MU": 30, "NL": 18, "NO": 15, "PK": 24,
    "PL": 28, "PS": 29, "PT": 25, "QA": 29, "RO": 24, "RS": 22, "SA": 24, "SC": 31,
    "SE": 24, "SI": 19, "SK": 24, "SM": 27, "TL": 23, "TN": 24, "TR": 26, "UA": 29,
    "VA": 22, "VG": 24, "XK": 20,
}


def sadece_rakam(metin):
    return "".join(c for c in metin if c.isdigit())


def luhn(rakamlar):
    """ISO/IEC 7812-1 Luhn check over a digit string."""
    toplam = 0
    for i, c in enumerate(reversed(rakamlar)):
        n = ord(c) - 48
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        toplam += n
    return toplam % 10 == 0


def kredi_karti(metin):
    """13-19 digits, known issuer prefix (ISO/IEC 7812 IIN ranges), Luhn."""
    r = sadece_rakam(metin)
    if not 13 <= len(r) <= 19 or len(set(r)) == 1:
        return False
    iki, dort = int(r[:2]), int(r[:4])
    bilinen = (
        r[0] == "4"                      # Visa
        or 51 <= iki <= 55               # Mastercard
        or 2221 <= dort <= 2720          # Mastercard 2-series
        or iki in (34, 37)               # American Express
        or r.startswith(("6011", "65"))  # Discover
        or 3528 <= dort <= 3589          # JCB
        or iki == 62                     # UnionPay
        or r.startswith("9792")          # Troy (TR)
    )
    return bilinen and luhn(r)


def tckn(metin):
    """T.C. kimlik no: 11 digits, first non-zero, digits 10 and 11 are checksums.
    Source: NVI algorithm (d10 = (7*odd - even) mod 10, d11 = sum(d1..d10) mod 10)."""
    if len(metin) != 11 or not metin.isdigit() or metin[0] == "0":
        return False
    d = [ord(c) - 48 for c in metin]
    tek = d[0] + d[2] + d[4] + d[6] + d[8]
    cift = d[1] + d[3] + d[5] + d[7]
    return (tek * 7 - cift) % 10 == d[9] and sum(d[:10]) % 10 == d[10]


def iban(metin):
    """ISO 13616: registered country length and mod-97 == 1."""
    s = "".join(metin.split()).upper()
    if IBAN_UZUNLUK.get(s[:2]) != len(s) or not (s.isascii() and s.isalnum()):
        return False
    duzen = s[4:] + s[:4]
    sayi = "".join(str(int(c, 36)) for c in duzen)
    return int(sayi) % 97 == 1
