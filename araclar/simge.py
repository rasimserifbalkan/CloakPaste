"""CloakPaste application icon (proje-baslama-talimatlari.md 5.15.4): the product's glyph inside the
shared Gelkansoft frame (koruma/tema/araclar/simge_uret.py: rounded square + accent gradient, white
glyph, ACIK tokens - the same frame the website draws).

Glyph: a clipboard whose two text lines are blacked out - "the pasted text, cloaked". 64-unit
canvas, no text, no font.

    python araclar/simge.py      # writes the three files below

Outputs:
    site-bilgileri/gorseller/simge.svg     64x64 viewBox, for the website
    pasteguard/arayuz/simge.svg            the same, loaded at run time for window icons
    araclar/simge.ico                      16/20/24/32/48/256 px, the exe icon (Nuitka --windows-icon-from-ico)

Both come from the shared tool unchanged: cerceve_svg() (64-unit canvas) and ico_uret().
"""

import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
ORTAK_ARAC = Path(r"D:\Projects\gelkansoft.com\koruma\tema\araclar")
sys.path.insert(0, str(KOK / "pasteguard" / "arayuz"))   # gelkansoft_tema (shared, copied unchanged)
sys.path.insert(0, str(ORTAK_ARAC))

from PySide6.QtGui import QGuiApplication  # noqa: E402

GLIF = (
    '<rect x="17" y="15" width="30" height="38" rx="5" fill="none" stroke="{cizgi}" stroke-width="4.5"/>'
    '<rect x="25" y="10" width="14" height="9" rx="3" fill="{cizgi}"/>'
    '<rect x="23" y="27" width="18" height="5.5" rx="2" fill="{cizgi}"/>'
    '<rect x="23" y="37.5" width="12" height="5.5" rx="2" fill="{cizgi}"/>'
)

SITE_SVG = KOK / "site-bilgileri" / "gorseller" / "simge.svg"
UYGULAMA_SVG = KOK / "pasteguard" / "arayuz" / "simge.svg"
ICO = KOK / "araclar" / "simge.ico"


def main():
    from simge_uret import ICO_BOYUTLARI, cerceve_svg, ico_uret
    QGuiApplication.instance() or QGuiApplication(sys.argv)
    svg = cerceve_svg(GLIF)
    for yol in (SITE_SVG, UYGULAMA_SVG):
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(svg + "\n", encoding="utf-8")
    ico_uret(GLIF, ICO)
    print(f"{SITE_SVG}\n{UYGULAMA_SVG}\n{ICO} ({ICO.stat().st_size} bytes, {len(ICO_BOYUTLARI)} sizes)")


if __name__ == "__main__":
    main()
