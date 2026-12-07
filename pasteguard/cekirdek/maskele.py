"""Replace findings with [LABEL_n] placeholders and restore them later.

The mapping (placeholder -> original) lives only in memory; callers must not persist it.
"""

import re

# Upper-case label (a prefix may add digits, e.g. CP4F2A1B_EMAIL), underscore, number.
YER_TUTUCU = re.compile(r"\[[A-Z][A-Z0-9_]{1,40}_\d{1,6}\]")


def maskele(metin, bulgular, eslesme=None, onek="", ayrilmis=()):
    """Return (masked text, mapping). Pass the previous mapping to keep numbering and reuse
    placeholders across calls: the same value always gets the same placeholder.

    onek: prefix inside the brackets ("CP4F2A1B_" -> [CP4F2A1B_EMAIL_1]); a random per-session
    prefix keeps placeholder-like text already present in files from ever matching ours.
    ayrilmis: placeholder names never to hand out (seen in other texts, unknown to the map)."""
    eslesme = dict(eslesme or {})
    ters = {deger: yt for yt, deger in eslesme.items()}
    kullanilan = set(eslesme) | set(YER_TUTUCU.findall(metin)) | set(ayrilmis)
    parcalar = []
    konum = 0
    for b in bulgular:
        deger = metin[b.bas:b.son]
        yt = ters.get(deger)
        if yt is None:
            n = 1
            while (yt := f"[{onek}{b.etiket}_{n}]") in kullanilan:
                n += 1
            kullanilan.add(yt)
            eslesme[yt] = deger
            ters[deger] = yt
        parcalar.append(metin[konum:b.bas])
        parcalar.append(yt)
        konum = b.son
    parcalar.append(metin[konum:])
    return "".join(parcalar), eslesme


def geri_coz(metin, eslesme):
    """Single pass, so a restored value that looks like a placeholder is not expanded again."""
    return YER_TUTUCU.sub(lambda m: eslesme.get(m.group(0), m.group(0)), metin)
