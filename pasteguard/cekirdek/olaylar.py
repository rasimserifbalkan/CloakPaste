"""Event log (JSON lines). Records what happened, never what was on the clipboard:
no value, no length, no text; only event kind, target app and finding-type counts."""

import json
import logging
from datetime import datetime

log = logging.getLogger(__name__)

OLAYLAR = ("uyari", "maskele", "yoksay", "geri_al", "geri_coz")
AZAMI_BAYT = 1_000_000  # beyond this the older half is dropped


def yaz(yol, olay, hedef=None, turler=None, zaman=None):
    """turler: {type: count}. Only str keys and int counts are accepted, so a value cannot
    slip in by mistake."""
    if olay not in OLAYLAR:
        raise ValueError(f"unknown event kind: {olay}")
    turler = {str(t): int(n) for t, n in (turler or {}).items()}
    kayit = {"zaman": (zaman or datetime.now()).isoformat(timespec="seconds"),
             "olay": olay, "hedef": hedef, "turler": turler}
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    if yol.stat().st_size > AZAMI_BAYT:
        _kirp(yol)


def _kirp(yol):
    satirlar = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_text("".join(satirlar[len(satirlar) // 2:]), encoding="utf-8")
    gecici.replace(yol)


def oku(yol, en_fazla=500):
    """Newest first. A damaged line is skipped and counted in the log, not fatal."""
    try:
        satirlar = yol.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    sonuc, bozuk = [], 0
    for satir in reversed(satirlar):
        try:
            k = json.loads(satir)
            k["zaman"] = datetime.fromisoformat(k["zaman"])
            if k["olay"] in OLAYLAR:
                sonuc.append(k)
        except (ValueError, KeyError, TypeError):
            bozuk += 1
            continue
        if len(sonuc) >= en_fazla:
            break
    if bozuk:
        log.warning("events: %d damaged lines skipped", bozuk)
    return sonuc


def ozet(kayitlar, baslangic):
    """Counts since `baslangic`: alerts, masked, ignored, and findings per type (from alerts)."""
    sayac = {o: 0 for o in OLAYLAR}
    turler = {}
    for k in kayitlar:
        if k["zaman"] < baslangic:
            continue
        sayac[k["olay"]] += 1
        if k["olay"] == "uyari":
            for t, n in k["turler"].items():
                turler[t] = turler.get(t, 0) + n
    return sayac, turler
