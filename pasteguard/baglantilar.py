"""Web addresses the program opens (only when the user clicks). One place, per UI language:
English pages live at the site root, Turkish ones under /tr/ (proje-baslama-talimatlari.md 1.10).
No tracking parameter is ever added (6.5)."""

from . import AD
from .ceviri import etkin_dil
from .lisans_istemcisi.urun_ayari import SITE_KODU

SITE = "https://gelkansoft.com"
DESTEK_EPOSTA = "support@gelkansoft.com"

_SAYFA = {   # key: (English path, Turkish path) under /<site code>/
    "urun": ("", ""),
    "satin_al": ("#surumler", "#surumler"),
    "sss": ("#sss", "#sss"),
    "kayip_anahtar": ("#anahtar", "#anahtar"),
    "gizlilik": ("privacy.html", "gizlilik.html"),
    "lisanslar": ("licenses.html", "lisanslar.html"),
    "rehber": ("guides/", "rehber/"),
}


def adres(ad, dil=None):
    en, tr = _SAYFA[ad]
    if (dil or etkin_dil()) == "tr":
        return f"{SITE}/tr/{SITE_KODU}/{tr}"
    return f"{SITE}/{SITE_KODU}/{en}"


def destek_postasi():
    return f"mailto:{DESTEK_EPOSTA}?subject={AD}"
