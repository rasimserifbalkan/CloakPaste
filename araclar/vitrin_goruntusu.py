"""Showcase screenshots of REAL use (site-bilgileri/gorseller/vitrin/): the running app detects a copy,
the alert card opens by itself, the user masks, and the Pro page - TR/EN x light/dark.

    python araclar/vitrin_goruntusu.py [output dir]

What is real: the tray app (Denetci) runs in this process exactly as installed; the sample text is put on
the Windows clipboard (as Ctrl+C would), the app's clipboard listener and detection worker find it, the
alert card opens through the normal flow, masking goes through the same code as the Mask button and
writes the clipboard. Capture: QWidget.grab() of the app's own windows (no desktop, no retouching, not
offscreen). Sample values are fake (.test domains, the 4111... test card, example IBANs, keys spelled
EXAMPLE).

The user's clipboard: every format on it is copied first and put back at the end, whatever happens
(.claude/rules/pasteguard.md). Data folder: a temporary one (the user's settings are not touched).
Runs from source, so the license is the developer mode (Pro on); the Pro page is shown in the free
state by giving the page the free license result.
"""

import os
import platform
import shutil
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("QT_SCALE_FACTOR", "1.5")
GECICI = Path(tempfile.mkdtemp(prefix="cp_vitrin_"))
os.environ["LOCALAPPDATA"] = str(GECICI)          # before the package reads its data folder
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from PySide6.QtCore import QMimeData  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from araclar.site_goruntusu import ORNEK  # noqa: E402
from pasteguard import AD, SURUM, ceviri  # noqa: E402
from pasteguard.arayuz.ayarlar_penceresi import LISANS_SAYFASI  # noqa: E402
from pasteguard.arayuz.tema import tercih_uygula  # noqa: E402
from pasteguard.arayuz.tepsi import Denetci  # noqa: E402
from pasteguard.cekirdek import ayarlar as ayar_dosyasi  # noqa: E402
from pasteguard.cekirdek.ayarlar import Ayarlar  # noqa: E402
from pasteguard.lisans_istemcisi.lisans import Durum, Sonuc  # noqa: E402
from pasteguard.yollar import veri_dizini  # noqa: E402


def bekle(uygulama, kosul, sure=10.0):
    son = time.time() + sure
    while time.time() < son:
        uygulama.processEvents()
        if kosul():
            return True
        time.sleep(0.02)
    return False


def yatis(uygulama, saniye=0.8):
    bekle(uygulama, lambda: False, saniye)


def pano_yedegi(pano):
    """Every format Qt sees on the clipboard, byte for byte."""
    kaynak = pano.mimeData()
    yedek = QMimeData()
    for bicim in kaynak.formats():
        yedek.setData(bicim, kaynak.data(bicim))
    return yedek


def main():
    cikti = Path(sys.argv[1]) if len(sys.argv) > 1 else KOK / "site-bilgileri" / "gorseller" / "vitrin"
    cikti.mkdir(parents=True, exist_ok=True)
    uygulama = QApplication(sys.argv)
    uygulama.setQuitOnLastWindowClosed(False)
    pano = QGuiApplication.clipboard()
    yedek = pano_yedegi(pano)
    bicimler = list(yedek.formats())
    try:
        for dil in ("tr", "en"):
            ceviri.arayuz_dili(uygulama, dil)   # as the product applies it
            for tema, ad in (("acik", "light"), ("koyu", "dark")):
                tercih_uygula(uygulama, tema)
                # fresh data folder per run; first-run intro already seen, alert in every app
                shutil.rmtree(veri_dizini(), ignore_errors=True)
                ayar_dosyasi.kaydet(Ayarlar(her_yerde=True, tanitim_goruldu=True, son_surum=SURUM),
                                    veri_dizini() / "ayarlar.json")
                d = Denetci(veri_dizini())
                yatis(uygulama)
                pano.setText(ORNEK[dil])                       # the "copy"
                if not bekle(uygulama, lambda: d._kart.uyari_acik()):
                    sys.exit("the alert card did not open")
                yatis(uygulama)
                d._kart.grab().save(str(cikti / f"01-kopyalama-uyarisi-{dil}-{ad}.png"))
                d._maskele()                                   # same path as the Mask button
                if not bekle(uygulama, lambda: "[" in pano.text()):
                    sys.exit("masking did not reach the clipboard")
                yatis(uygulama)
                d._kart.grab().save(str(cikti / f"02-maskelendi-{dil}-{ad}.png"))
                d._kart.hide()
                d._ayarlari_ac(LISANS_SAYFASI)
                d._pencere.lisans_goster(Sonuc(Durum.UCRETSIZ, 0), None, None)
                yatis(uygulama)
                d._pencere.grab().save(str(cikti / f"03-pro-sayfasi-{dil}-{ad}.png"))
                d._pencere.close()
                d._tepsi.hide()
                d.deleteLater()
                yatis(uygulama, 0.3)
    finally:
        pano.setMimeData(yedek)                             # the user's clipboard back, every format
        uygulama.processEvents()
        # Qt offers OLE data lazily: without a flush the restored content vanished when this script
        # exited (2026-09-29 accident, tasks/lessons.md). Render every format now so it outlives us.
        import ctypes
        if ctypes.windll.ole32.OleFlushClipboard() != 0:
            print("WARNING: clipboard flush failed; the restored content may be lost on exit")
        geri = list(pano.mimeData().formats())
        print(f"clipboard restored: {len(bicimler)} format(s) before, {len(geri)} after")
        shutil.rmtree(GECICI, ignore_errors=True)
    (cikti / "MANIFEST.md").write_text("\n".join([
        f"# {AD} — showcase (vitrin)", "",
        f"Taken {datetime.now():%Y-%m-%d} with `python araclar/vitrin_goruntusu.py` from {AD} {SURUM} (source), "
        f"Windows {platform.release()} build {sys.getwindowsversion().build}, scale 1.5x.", "",
        "Real use: the running app finds a sample text copied to the Windows clipboard, its alert card opens "
        "through the normal flow, masking runs through the Mask button's code and rewrites the clipboard. "
        "Captured with `QWidget.grab()` (the app's own window pixels; no desktop, no retouching, not offscreen). "
        "Sample values are fake (.test domains, the 4111… test card, example IBANs, keys spelled EXAMPLE); no "
        "personal data, no machine name. The user's clipboard was saved and restored.", "",
        "| File | Shows |", "|---|---|",
        "| `01-kopyalama-uyarisi-<tr|en>-<light|dark>.png` | Right after copying: alert card with the types found and the masked preview |",
        "| `02-maskelendi-*.png` | After clicking Mask: placeholders are on the clipboard, Undo is offered |",
        "| `03-pro-sayfasi-*.png` | The Pro page as a free user sees it (table from ozellikler.py) |",
        "", "The Pro page's price line is below the fold here; see `../sayfalar/07b-pro-fiyat-*.png`.",
    ]) + "\n", encoding="utf-8")
    print(f"{len(list(cikti.glob('*.png')))} PNG + MANIFEST.md -> {cikti}")


if __name__ == "__main__":
    main()
