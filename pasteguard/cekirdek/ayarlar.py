"""User settings in a JSON file. Holds configuration only, never a captured value."""

import json
import logging
import os
from dataclasses import asdict, dataclass, field, fields

log = logging.getLogger(__name__)


@dataclass
class Ayarlar:
    her_yerde: bool = False                            # alert in every app, not only AI chats
    kapali_turler: list = field(default_factory=list)  # finding types switched off
    sozluk: list = field(default_factory=list)         # user's own sensitive terms
    dil: str = "sistem"                                # "sistem" (Windows display language), "tr", "en"
    tema: str = "sistem"                               # "sistem", "acik", "koyu"
    bildirimler: bool = True                           # information balloons (the alert card always shows)
    tanitim_goruldu: bool = False                      # first-run intro shown (or skipped) once
    son_surum: str = ""                                # version whose "What's new" was shown
    site_surumu_bildirildi: bool = False               # Store build: "the site build is installed too" told once
    pencere: str = ""                                  # main window geometry (Qt saveGeometry, base64)


def yukle(yol):
    """Return (settings, broken). A broken file is moved aside, never silently overwritten,
    so the caller can tell the user what happened."""
    try:
        ham = json.loads(yol.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Ayarlar(), False
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        log.warning("settings unreadable (%s), moved aside", type(e).__name__)
        os.replace(yol, yol.with_name(yol.name + ".bozuk"))
        return Ayarlar(), True
    if not isinstance(ham, dict):
        os.replace(yol, yol.with_name(yol.name + ".bozuk"))
        return Ayarlar(), True
    varsayilan = Ayarlar()
    degerler = {}
    for f in fields(Ayarlar):
        deger = ham.get(f.name, getattr(varsayilan, f.name))
        if type(deger) is not type(getattr(varsayilan, f.name)):
            log.warning("settings: wrong type for %s, default used", f.name)
            deger = getattr(varsayilan, f.name)
        degerler[f.name] = deger
    degerler["kapali_turler"] = [t for t in degerler["kapali_turler"] if isinstance(t, str)]
    degerler["sozluk"] = temiz_sozluk(degerler["sozluk"])
    return Ayarlar(**degerler), False


def oku_tercih(yol):
    """Read-only peek at start-up (language and theme are needed before the tray loads the
    file). Never moves a broken file aside: the tray's yukle() does that and tells the user.
    Returns (settings, readable)."""
    try:
        ham = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return Ayarlar(), False
    if not isinstance(ham, dict):
        return Ayarlar(), False
    varsayilan = Ayarlar()
    return Ayarlar(**{f.name: ham[f.name] if type(ham.get(f.name)) is type(getattr(varsayilan, f.name))
                      else getattr(varsayilan, f.name) for f in fields(Ayarlar)}), True


def kaydet(ayarlar, yol):
    """Atomic: a crash mid-write leaves the previous file intact."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_text(json.dumps(asdict(ayarlar), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(gecici, yol)


def temiz_sozluk(terimler):
    """Trimmed, non-empty, unique (case-insensitive), in the user's order."""
    gorulen, sonuc = set(), []
    for t in terimler:
        if not isinstance(t, str):
            continue
        t = " ".join(t.split())
        if t and t.casefold() not in gorulen:
            gorulen.add(t.casefold())
            sonuc.append(t)
    return sonuc
