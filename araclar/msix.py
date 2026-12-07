"""Microsoft Store package (MSIX) from the release dist folder.

    python araclar/msix.py             pack build/CloakPaste-<version>.msix (for Partner Center)
    python araclar/msix.py --kayit     also register the unpacked layout for a local test (Developer Mode)
    python araclar/msix.py --kaldir    remove the locally registered package
    python araclar/msix.py --yerel --kayit / --yerel --kaldir   the same with the local test identity

Input is only the dist folder araclar/derle.py signed, verified and smoke-tested: the exe must carry this
version and a valid integrity signature, or nothing is packed. The Store signs the package after
certification; the files inside (the exe and its own integrity signature) are not changed by that.
The site download (Inno Setup installer) is built by derle.py as before.
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
import winreg
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from araclar.derle import CIKTI, EXE  # noqa: E402
from pasteguard import AD, SURUM  # noqa: E402
from pasteguard.cekirdek import butunluk  # noqa: E402
from pasteguard.lisans_istemcisi import urun_ayari  # noqa: E402

SABLON = KOK / "araclar" / "msix" / "AppxManifest.xml"
DUZEN = CIKTI / "msix" / AD                  # unpacked package layout
PAKET_ADI = "GelkanSoft.CloakPaste"         # Partner Center reservation (manifest Identity/Name)
# Local audit and WACK on a machine where the Store copy is installed: the real identity would replace it, so
# tests use this identity, protocol and alias (only in the test layout; the package sent to the Store keeps the
# real ones). The one-click link cannot be tested here: the product accepts only gelkansoft-cloakpaste.
YEREL = {"ad": PAKET_ADI + ".Yerel", "protokol": "gelkansoft-cloakpaste-yerel", "alias": "cloakpaste-yerel.exe",
         "gorunen": "CloakPaste (local test)"}
SIMGE = KOK / "pasteguard" / "arayuz" / "simge.svg"
# Package logo files, the size each one is shown at (scale 100)
VARLIKLAR = {"StoreLogo.png": 50, "Square44x44Logo.png": 44, "Square150x150Logo.png": 150}


def paket_surumu():
    """Store versions have four parts; the last is reserved for the Store and stays 0."""
    parca = SURUM.split(".")
    if len(parca) != 3 or not all(p.isdigit() for p in parca):
        sys.exit(f"SURUM {SURUM!r} is not major.minor.patch")
    return f"{SURUM}.0"


def sdk_araci(ad):
    """makeappx.exe from the newest Windows SDK (x64)."""
    kok = Path(r"C:\Program Files (x86)\Windows Kits\10\bin")
    adaylar = sorted(kok.glob(f"10.*/x64/{ad}"), key=lambda p: [int(x) for x in p.parent.parent.name.split(".")])
    if not adaylar:
        sys.exit(f"{ad} not found under {kok}: install the Windows SDK")
    return adaylar[-1]


def dist_dogrula():
    """The dist must be this version's signed release build (derle.py), nothing else."""
    if not EXE.is_file():
        sys.exit(f"{EXE} missing: run python araclar/derle.py first")
    import win32api
    bilgi = win32api.GetFileVersionInfo(str(EXE), "\\")
    ms, ls = bilgi["FileVersionMS"], bilgi["FileVersionLS"]
    exe_surumu = f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}"
    if exe_surumu != SURUM:
        sys.exit(f"dist exe is {exe_surumu}, source is {SURUM}: rebuild with derle.py")
    if not butunluk.dogrula(EXE.read_bytes(), urun_ayari.SITE_KODU, urun_ayari.DERLEME):
        sys.exit("dist exe has no valid integrity signature: not packed")


def varliklari_ciz(klasor):
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    QGuiApplication.instance() or QGuiApplication(["msix"])
    cizici = QSvgRenderer(str(SIMGE))
    klasor.mkdir(parents=True, exist_ok=True)
    for ad, boyut in VARLIKLAR.items():
        resim = QImage(boyut, boyut, QImage.Format.Format_ARGB32)
        resim.fill(Qt.GlobalColor.transparent)
        p = QPainter(resim)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cizici.render(p, QRectF(0, 0, boyut, boyut))
        p.end()
        if not resim.save(str(klasor / ad)):
            sys.exit(f"cannot write {ad}")


def duzen(yerel):
    return DUZEN.with_name(AD + "-Yerel") if yerel else DUZEN


def manifest(yerel):
    metin = SABLON.read_text(encoding="utf-8").replace("{SURUM}", paket_surumu())
    if yerel:
        for eski, yeni in ((f'Name="{PAKET_ADI}"', f'Name="{YEREL["ad"]}"'),
                           ('Name="gelkansoft-cloakpaste"', f'Name="{YEREL["protokol"]}"'),
                           ('Alias="cloakpaste.exe"', f'Alias="{YEREL["alias"]}"'),
                           ("<DisplayName>CloakPaste</DisplayName>", f"<DisplayName>{YEREL['gorunen']}</DisplayName>")):
            if metin.count(eski) != 1:
                sys.exit(f"manifest template changed: {eski!r} not found exactly once")
            metin = metin.replace(eski, yeni)
    return metin


def duzen_kur(yerel=False):
    hedef = duzen(yerel)
    if hedef.exists():
        shutil.rmtree(hedef)
    shutil.copytree(EXE.parent, hedef)
    (hedef / "AppxManifest.xml").write_text(manifest(yerel), encoding="utf-8")
    varliklari_ciz(hedef / "Assets")


def paketle(yerel=False):
    cikti = CIKTI / f"{AD}-{SURUM}{'-YEREL' if yerel else ''}.msix"
    subprocess.run([str(sdk_araci("makeappx.exe")), "pack", "/o", "/d", str(duzen(yerel)), "/p", str(cikti)], check=True)
    print(f"{cikti}\nSHA256 {hashlib.sha256(cikti.read_bytes()).hexdigest()}")
    return cikti


def gelistirici_modu():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock") as a:
            return winreg.QueryValueEx(a, "AllowDevelopmentWithoutDevLicense")[0] == 1
    except OSError:
        return False


def powershell(komut):
    return subprocess.run(["powershell", "-NoProfile", "-Command", komut], capture_output=True, text=True)


def store_kurulu():
    """The Store-signed CloakPaste is installed for this user (the real product, not a test layout)."""
    s = powershell(f"(Get-AppxPackage -Name {PAKET_ADI} | Where-Object SignatureKind -eq 'Store' | Measure-Object).Count")
    return s.stdout.strip() not in ("", "0")


def kaydet(yerel=False):
    """Local test only: registers the unpacked layout (no certificate). Needs Developer Mode, which this tool
    never switches on. With the real identity it refuses when the Store copy is installed (it would be replaced)."""
    if not gelistirici_modu():
        sys.exit("Developer Mode is off (Settings > For developers): the layout cannot be registered")
    if not yerel and store_kurulu():
        sys.exit("the Store copy is installed: use --yerel (the real identity would replace it)")
    s = powershell(f"Add-AppxPackage -Register '{duzen(yerel) / 'AppxManifest.xml'}'")
    if s.returncode:
        sys.exit(f"Add-AppxPackage failed: {s.stderr.strip()[:600]}")
    print(f"registered {YEREL['ad'] if yerel else PAKET_ADI} from {duzen(yerel)}")


def kaldir(yerel=False):
    if not yerel and store_kurulu():
        sys.exit("the Store copy is installed: --kaldir without --yerel would remove the user's installation")
    ad = YEREL["ad"] if yerel else PAKET_ADI
    s = powershell(f"Get-AppxPackage -Name {ad} | Remove-AppxPackage")
    if s.returncode:
        sys.exit(f"Remove-AppxPackage failed: {s.stderr.strip()[:600]}")
    print(f"removed {ad}")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--kayit", action="store_true", help="register the layout for a local test (Developer Mode)")
    a.add_argument("--kaldir", action="store_true", help="remove the locally registered package")
    a.add_argument("--yerel", action="store_true", help="test identity (GelkanSoft.CloakPaste.Yerel) for local audit/WACK")
    args = a.parse_args()
    if args.kaldir:
        kaldir(args.yerel)
        return
    dist_dogrula()
    duzen_kur(args.yerel)
    paketle(args.yerel)
    if args.kayit:
        kaydet(args.yerel)


if __name__ == "__main__":
    main()
