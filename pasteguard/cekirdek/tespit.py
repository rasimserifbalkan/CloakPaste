"""Run every rule over a text and return non-overlapping findings."""

from bisect import bisect_right
from dataclasses import dataclass

from .desenler import KURALLAR


@dataclass(frozen=True)
class Bulgu:
    """Position only. The value is never stored here, so a finding can be logged safely."""
    tur: str
    etiket: str
    bas: int
    son: int


def _aday_sonlar(deger):
    """Candidate end offsets for a trimmed rule: full match, then before each separator."""
    yield len(deger)
    for i in range(len(deger) - 1, 0, -1):
        if deger[i] in " -":
            yield i


def _araliklar(metin, kural):
    if kural.bul is not None:
        yield from kural.bul(metin)
        return
    for m in kural.desen.finditer(metin):
        g = m.lastindex if kural.grup == -1 else kural.grup
        if g is None:
            continue
        if m.start() and metin[m.start() - 1] in kural.sol_sinir:
            continue
        yield m.span(g)


def _eslesmeler(metin, kural):
    for bas, son in _araliklar(metin, kural):
        if kural.dogrula is None:
            yield Bulgu(kural.tur, kural.etiket, bas, son)
            continue
        deger = metin[bas:son]
        for n in (_aday_sonlar(deger) if kural.kirp else (len(deger),)):
            if kural.dogrula(deger[:n]):
                yield Bulgu(kural.tur, kural.etiket, bas, bas + n)
                break


def tespit(metin, kurallar=KURALLAR):
    """Findings sorted by position. On overlap the longer match wins, then the earlier rule."""
    adaylar = []
    for sira, kural in enumerate(kurallar):
        for b in _eslesmeler(metin, kural):
            adaylar.append((b.son - b.bas, -sira, b))
    adaylar.sort(key=lambda a: (a[0], a[1]), reverse=True)
    # Chosen findings never overlap, so sorted by start their ends are sorted too; a new
    # candidate only has to be checked against its two neighbours.
    baslar, secilen = [], []
    for _, _, b in adaylar:
        i = bisect_right(baslar, b.bas)
        if (i and secilen[i - 1].son > b.bas) or (i < len(secilen) and secilen[i].bas < b.son):
            continue
        baslar.insert(i, b.bas)
        secilen.insert(i, b)
    return secilen
