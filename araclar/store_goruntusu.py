"""Microsoft Store screenshots, 1920x1080, English UI.

The window content is the real window capture made by araclar/site_goruntusu.py (sayfalar/*-en-*.png:
real windows on screen, QWidget.grab(), fake sample values, clipboard never touched). This tool only places
those captures unchanged on a plain neutral background, centred, with a soft shadow; nothing inside a window
is drawn or edited here. Run site_goruntusu.py first.

    python araclar/store_goruntusu.py   ->  site-bilgileri/gorseller/store-en/store-0N-*.png
"""

import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

KOK = Path(__file__).resolve().parent.parent
KAYNAK = KOK / "site-bilgileri" / "gorseller" / "sayfalar"
CIKTI = KOK / "site-bilgileri" / "gorseller" / "store-en"
EN, BOY = 1920, 1080
ARA = 48                      # gap between two windows on one image
ZEMIN = {"acik": QColor("#E9ECF1"), "koyu": QColor("#1B1F27")}

# (output name, background, source captures placed side by side)
GORSELLER = [
    ("store-01-alert-before-after.png", "acik", ["01-uyari-en-light", "02-maskelendi-en-light"]),
    ("store-02-custom-terms.png", "acik", ["05-ozel-sozluk-en-light"]),
    ("store-03-activity.png", "acik", ["06-olaylar-en-light"]),
    ("store-04-pro.png", "acik", ["07-pro-en-light"]),
    ("store-05-dark-theme.png", "koyu", ["04-algilama-en-dark"]),
]


def golge(p, kutu, koyu):
    """A soft drop shadow: a few widening, fading rounded rectangles behind the window."""
    for i in range(14, 0, -1):
        renk = QColor(0, 0, 0, (6 if koyu else 4) + (14 - i))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(renk)
        p.drawRoundedRect(kutu.adjusted(-i, -i + 6, i, i + 6), 8 + i, 8 + i)


def uret(ad, zemin, kaynaklar):
    resimler = []
    for k in kaynaklar:
        r = QImage(str(KAYNAK / f"{k}.png"))
        if r.isNull():
            sys.exit(f"{k}.png missing in {KAYNAK}: run python araclar/site_goruntusu.py first")
        resimler.append(r)
    toplam = sum(r.width() for r in resimler) + ARA * (len(resimler) - 1)
    yukseklik = max(r.height() for r in resimler)
    if toplam > EN - 64 or yukseklik > BOY - 64:
        sys.exit(f"{ad}: captures {toplam}x{yukseklik} do not fit {EN}x{BOY} with a margin")
    tuval = QImage(EN, BOY, QImage.Format.Format_RGB32)
    tuval.fill(ZEMIN[zemin])
    p = QPainter(tuval)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    x = (EN - toplam) // 2
    for r in resimler:
        y = (BOY - r.height()) // 2
        kutu = QRect(x, y, r.width(), r.height())
        # the alert card capture carries its own soft shadow in a transparent margin; windows do not
        if QColor(r.pixelColor(0, 0)).alpha() == 255:
            golge(p, kutu, zemin == "koyu")
        p.drawImage(QPoint(x, y), r)          # the capture itself, pixel for pixel
        x += r.width() + ARA
    p.end()
    CIKTI.mkdir(parents=True, exist_ok=True)
    if not tuval.save(str(CIKTI / ad)):
        sys.exit(f"cannot write {ad}")
    return [k + ".png" for k in kaynaklar]


def main():
    QGuiApplication.instance() or QGuiApplication(sys.argv)
    satirlar = []
    for ad, zemin, kaynaklar in GORSELLER:
        kullanilan = uret(ad, zemin, kaynaklar)
        satirlar.append(f"| {ad} | {zemin} | {', '.join(kullanilan)} |")
    (CIKTI / "MANIFEST.md").write_text(
        "# Microsoft Store screenshots (English, 1920x1080)\n\n"
        "Made with `python araclar/store_goruntusu.py` from the real window captures in `../sayfalar/` "
        "(`python araclar/site_goruntusu.py`: real windows, `QWidget.grab()`, fake sample values, clipboard not "
        "touched). The captures are placed unchanged on a plain background with a soft shadow; nothing inside a "
        "window is drawn or edited.\n\n| File | Background | Window capture(s) |\n|---|---|---|\n"
        + "\n".join(satirlar) + "\n", encoding="utf-8")
    print(f"{len(GORSELLER)} PNG + MANIFEST.md -> {CIKTI}")


if __name__ == "__main__":
    main()
