"""Detection rules. Each rule names the source of its format.

Rules stay free of catastrophic backtracking: no nested quantifiers, every repeat bounded.
"""

import re
from dataclasses import dataclass
from typing import Callable

from . import dogrulayici


@dataclass(frozen=True)
class Kural:
    tur: str            # finding type; UI name comes from ceviri "tur.<tur>"
    etiket: str         # placeholder label written into masked text, e.g. EMAIL -> [EMAIL_1]
    desen: re.Pattern | None = None
    grup: int = 0       # regex group holding the value; -1 = whichever alternative group matched
    dogrula: Callable[[str], bool] | None = None
    kirp: bool = False  # on failed validation, retry prefixes ending before each space/dash
    sol_sinir: frozenset = frozenset()  # a match preceded by one of these is rejected
    bul: Callable | None = None  # custom finder yielding (start, end); replaces desen


_ORNEK_ALANLAR = {"example.com", "example.org", "example.net", "localhost"}


def _eposta(deger):
    yerel, _, alan = deger.rpartition("@")
    alan = alan.lower()
    return (
        alan not in _ORNEK_ALANLAR
        and not alan.endswith(".example")
        and yerel.lower() not in ("git", "noreply", "no-reply")
    )


_YER_TUTUCU = ("your", "xxx", "example", "changeme", "placeholder", "redacted", "***", "<", ">")


def _gizli_deger(deger):
    """Value of a `password = ...` style assignment. Rejects templates and code references."""
    kucuk = deger.lower()
    if deger[0] in "$%{[@" or any(p in kucuk for p in _YER_TUTUCU) or len(set(deger)) < 4:
        return False
    # An unquoted bare identifier (config.api_key, os.environ) is code, not a secret.
    return not re.fullmatch(r"[A-Za-z_][A-Za-z_.]*", deger)


# Characters that must not precede a match. Checked in code instead of a leading \b or
# lookbehind: those disable re's literal-prefix search (measured 473 ms -> 2 ms per MB).
KELIME = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_")
ALFANUM = KELIME - {"_"}

_E_YEREL = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._%+-")
_E_ALAN = re.compile(r"@(?:[A-Za-z0-9-]{1,63}\.){1,8}[A-Za-z]{2,24}\b")


def _eposta_bul(metin):
    """Anchor on '@' (fast literal search), then walk left over the local part."""
    for m in _E_ALAN.finditer(metin):
        bas = m.start()
        while bas > 0 and metin[bas - 1] in _E_YEREL and m.start() - bas < 65:
            bas -= 1
        if 0 < m.start() - bas <= 64 and not (bas > 0 and metin[bas - 1] in _E_YEREL):
            yield bas, m.end()


_G_OP = re.compile(r"[:=]")
# Keyword right before the operator. "_" may precede it (DB_PASSWORD), a letter may not.
_G_ANAHTAR = re.compile(
    r"(?i)(?:password|passwd|pwd|parola|sifre|şifre|secret|api[_-]?key|access[_-]?key|token)"
    r"[\"']?\s{0,3}\Z")
_G_SON = frozenset("daetynDAETYN")
_G_DEGER = re.compile(r"""\s{0,3}(?:"([^"\s]{6,200})"|'([^'\s]{6,200})'|([^\s"'(),;\[\]]{8,200}))""")


def _gizli_bul(metin):
    """Anchor on ':' / '=' (a keyword-first regex costs ~2 s per MB with IGNORECASE), then
    look back for the keyword and forward for the value."""
    for op in _G_OP.finditer(metin):
        i = op.start()
        j = i - 1
        while j >= 0 and metin[j] in " 	\"'":
            j -= 1
        # Every keyword ends in one of these letters; most operators are rejected here.
        if j < 0 or metin[j] not in _G_SON:
            continue
        pencere = max(0, i - 24)
        a = _G_ANAHTAR.search(metin, pencere, i)
        if a is None or (a.start() and metin[a.start() - 1] in ALFANUM):
            continue
        d = _G_DEGER.match(metin, i + 1)
        if d is not None:
            yield d.span(d.lastindex)


KURALLAR = (
    # PEM private key block (RFC 7468). Second rule catches a block cut off before END.
    Kural("ozel_anahtar", "PRIVATE_KEY", re.compile(
        r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----[\s\S]{0,20000}?-----END [A-Z ]{0,30}PRIVATE KEY-----")),
    Kural("ozel_anahtar", "PRIVATE_KEY", re.compile(
        r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----[A-Za-z0-9+/=\s]{0,20000}")),
    # Anthropic: "sk-ant-" prefix (console.anthropic.com key format).
    Kural("api_anahtari", "API_KEY", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,200}"), sol_sinir=KELIME),
    # OpenAI: "sk-", "sk-proj-", "sk-svcacct-", "sk-admin-" (platform.openai.com key format).
    Kural("api_anahtari", "API_KEY", re.compile(r"sk-(?!ant-)[A-Za-z0-9_-]{20,200}"), sol_sinir=KELIME),
    # AWS access key id: AKIA (long-term) / ASIA (temporary), 20 chars (AWS IAM docs).
    Kural("api_anahtari", "API_KEY", re.compile(r"A(?:KIA|SIA)[0-9A-Z]{16}\b"), sol_sinir=KELIME),
    # GitHub tokens: ghp_/gho_/ghu_/ghs_/ghr_ + 36, fine-grained github_pat_ (GitHub docs,
    # "About authentication to GitHub" -> token formats).
    Kural("api_anahtari", "API_KEY", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,255}\b"), sol_sinir=KELIME),
    Kural("api_anahtari", "API_KEY", re.compile(r"github_pat_[A-Za-z0-9_]{22,255}\b"), sol_sinir=KELIME),
    # Slack tokens: xoxb/xoxp/xoxa/xoxr/xoxs (Slack API docs, token types).
    Kural("api_anahtari", "API_KEY", re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,250}"), sol_sinir=KELIME),
    # Google API key: "AIza" + 35 (Google Cloud API keys).
    Kural("api_anahtari", "API_KEY", re.compile(r"AIza[0-9A-Za-z_-]{35}"), sol_sinir=KELIME),
    # Stripe secret / restricted keys (Stripe docs, API keys).
    Kural("api_anahtari", "API_KEY", re.compile(r"[sr]k_(?:live|test)_[0-9A-Za-z]{24,247}\b"), sol_sinir=KELIME),
    # JWT: three base64url segments, header and payload are JSON objects ("eyJ" = '{"').
    Kural("token", "TOKEN", re.compile(
        r"eyJ[A-Za-z0-9_-]{10,4000}\.eyJ[A-Za-z0-9_-]{10,8000}\.[A-Za-z0-9_-]{10,1000}"), sol_sinir=KELIME),
    # Secret assignment with a context keyword; only the value is masked.
    Kural("gizli", "SECRET", bul=_gizli_bul, dogrula=_gizli_deger),
    # IBAN (ISO 13616), compact or in groups of four.
    Kural("iban", "IBAN", re.compile(r"[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b"),
          dogrula=dogrulayici.iban, kirp=True, sol_sinir=KELIME),
    # Payment card, optionally grouped with spaces or dashes. The lookbehind sits after the
    # first digit so re can still use its fast first-character scan.
    Kural("kredi_karti", "CARD", re.compile(r"\d(?<![\d-]\d)(?:[ -]?\d){12,18}(?![\d-])"),
          dogrula=dogrulayici.kredi_karti, kirp=True),
    Kural("tckn", "TCKN", re.compile(r"[1-9](?<!\d[1-9])\d{10}(?!\d)"), dogrula=dogrulayici.tckn),
    # E-mail (RFC 5321 length limits: local part 64, label 63).
    Kural("eposta", "EMAIL", bul=_eposta_bul, dogrula=_eposta),
)


def _kelime(c):
    return c.isalnum() or c == "_"


# Turkish dotted/dotless i fold to "i" so that ISTANBUL, İstanbul and ıstanbul all match
# "istanbul" (errs on the safe side). str.lower() alone turns İ into two characters.
_TR_KATLA = {0x130: "i", 0x131: "i"}


def _normal(metin):
    """Lower-cased copy with the SAME length, so offsets map back to the original text."""
    t = metin.translate(_TR_KATLA)
    kucuk = t.lower()
    if len(kucuk) == len(t):
        return kucuk
    return "".join(c if len(c.lower()) != 1 else c.lower() for c in t)


def sozluk_kurali(terimler):
    """User terms (customer names, project code names). Case-insensitive; words inside a term
    match any run of whitespace; a term is not found inside a longer word ("Acme" in
    "Acmeler"). A regex alternation of the terms costs time linear in their number (500 terms:
    9 s per MB), so each term's first word is located with str.find and the rest is checked
    in place."""
    if not terimler:
        return None
    ilk_kelimeye_gore = {}
    for t in terimler:
        kelimeler = _normal(t).split()
        ilk_kelimeye_gore.setdefault(kelimeler[0], []).append(kelimeler[1:])
    for devamlar in ilk_kelimeye_gore.values():
        devamlar.sort(key=lambda d: sum(map(len, d)) + len(d), reverse=True)  # longest first

    def _son(metin, norm, konum, devam):
        for k in devam:
            bosluk = konum
            while bosluk < len(metin) and metin[bosluk].isspace():
                bosluk += 1
            if bosluk == konum or not norm.startswith(k, bosluk):
                return None
            konum = bosluk + len(k)
        return konum

    def bul(metin):
        norm = _normal(metin)
        for ilk, devamlar in ilk_kelimeye_gore.items():
            i = norm.find(ilk)
            while i != -1:
                if not (i and _kelime(metin[i - 1]) and _kelime(metin[i])):
                    for devam in devamlar:
                        s = _son(metin, norm, i + len(ilk), devam)
                        if s is not None and not (s < len(metin) and _kelime(metin[s]) and _kelime(metin[s - 1])):
                            yield i, s
                            break
                i = norm.find(ilk, i + 1)

    return Kural("ozel", "TERM", bul=bul)


def kurallari_kur(kapali_turler=(), sozluk=()):
    """Active rule list for the given settings."""
    kurallar = [k for k in KURALLAR if k.tur not in kapali_turler]
    if "ozel" not in kapali_turler and (k := sozluk_kurali(sozluk)) is not None:
        kurallar.append(k)
    return tuple(kurallar)


# Every finding type, most damaging leak first (rule order), then the user's own terms.
TURLER = tuple(dict.fromkeys(k.tur for k in KURALLAR)) + ("ozel",)
