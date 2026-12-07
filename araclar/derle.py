"""Release build (proje-baslama-talimatlari.md 8.2, koruma/butunluk-imzasi.md section 5):
compile -> smoke test -> sign -> verify -> tamper test -> smoke test again -> installer -> SHA256.
An exe that does not start, or is unsigned or unverified, is never released (exit code 1).

    python araclar/derle.py            # release: refuses without public keys and build key
    python araclar/derle.py --deneme   # trial build with a throwaway build key, not for release

Output: build/CloakPaste.dist/CloakPaste.exe (Nuitka --standalone folder, option A) and
build/CloakPaste-Setup-<version>.exe. A trial build's installer is named ...-DENEME.exe so it can
never be mistaken for a release (its exe fails the real build key: Pro off for every buyer).
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from araclar import imzala  # noqa: E402
from pasteguard import AD, SURUM  # noqa: E402
from pasteguard.cekirdek import butunluk  # noqa: E402
from pasteguard.lisans_istemcisi import urun_ayari  # noqa: E402
from pasteguard.lisans_istemcisi.urun_ayari import SITE_KODU  # noqa: E402

CIKTI = KOK / "build"
EXE = CIKTI / f"{AD}.dist" / f"{AD}.exe"


ANAHTAR_DOSYASI = KOK / "pasteguard" / "lisans_istemcisi" / "urun_ayari.py"


def _acik(pem_yolu):
    from cryptography.hazmat.primitives import serialization
    ozel = serialization.load_pem_private_key(pem_yolu.read_bytes(), password=None)
    return ozel.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def on_kontrol():
    """Release gate: every public key set, and the build key on this machine is the one
    whose public half the program carries."""
    # Pro is sold as "all 1.x updates included": nothing below 1.0.0 is ever released
    # (manager decision 2026-09-29). Trial builds may stay on 0.x.
    if int(SURUM.split(".")[0]) < 1:
        sys.exit(f"release version must be >= 1.0.0 (SURUM = {SURUM}); use --deneme for a trial build")
    eksik = [ad for ad, deger in (("URUN", urun_ayari.URUN),
                                  ("ETKINLESTIRME", urun_ayari.ETKINLESTIRME),
                                  ("DERLEME", urun_ayari.DERLEME)) if not deger]
    if eksik:
        sys.exit(f"public keys missing in urun_ayari.py: {', '.join(eksik)} (use --deneme for a trial build)")
    if not imzala.VARSAYILAN_ANAHTAR.exists():
        sys.exit(f"build key missing: {imzala.VARSAYILAN_ANAHTAR} (araclar/imzala.py --anahtar-uret)")
    if urun_ayari.DERLEME.get(imzala.ANAHTAR_NO) != _acik(imzala.VARSAYILAN_ANAHTAR):
        sys.exit("the build key on this machine does not match DERLEME in urun_ayari.py")


def deneme_anahtari(klasor):
    """Throwaway build key pair for a trial build: its public half is compiled in only for
    the duration of the build (the source file is restored afterwards)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    pem = klasor / "deneme_derleme.pem"
    pem.write_bytes(Ed25519PrivateKey.generate().private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return pem


def uia_sarmalayici():
    """comtypes writes its UI Automation wrapper into comtypes/gen at run time; Program Files
    is not writable, so it is generated here and compiled in (--include-package=comtypes.gen)."""
    import comtypes.client
    comtypes.client.GetModule("UIAutomationCore.dll")


# The product's own Nuitka cache (module-cache, zig compiler + its caches, downloads). The machine-wide
# %LOCALAPPDATA%\Nuitka cache is shared by every product built here; on 2026-09-29, after other
# products' builds, it produced a CloakPaste exe that died at start-up ("init_fs_encoding ... no codec
# search functions registered", exe 9 MB short). The same command with an empty private cache built a
# working exe (urunler/PasteGuard/10). Short path on purpose: comtypes.gen module names break MAX_PATH
# under a deep folder.
NUITKA_ONBELLEGI = KOK / "build" / "nk"
MODUL_ONBELLEGI = NUITKA_ONBELLEGI / "module-cache"


def nuitka_ortami():
    return {**os.environ, "NUITKA_CACHE_DIR": str(NUITKA_ONBELLEGI),
            "ZIG_GLOBAL_CACHE_DIR": str(NUITKA_ONBELLEGI / "zig-global"),
            "ZIG_LOCAL_CACHE_DIR": str(NUITKA_ONBELLEGI / "zig-local")}


def onbellegi_temizle():
    """Release builds start from an empty module cache (a poisoned entry made fresh exes crash now
    and then at start-up, BlockFocus, proje-baslama-talimatlari.md 18). It is Nuitka's own
    rebuildable cache in this product's build folder, no user data."""
    if MODUL_ONBELLEGI.exists():
        shutil.rmtree(MODUL_ONBELLEGI)
        print(f"removed {MODUL_ONBELLEGI}")


QT_CEVIRI_HEDEF = "PySide6/translations"

# 8.5 package trimming (measured 2026-10-09 on the 1.0.3 dist; each one shown unused, see derle()):
# qt6pdf.dll (PDFium) and three platform plugins besides qwindows; pythoncom*.dll, which Nuitka adds with any
# win32* module although nothing here imports pythoncom (--mcp runs without it, tested).
DISLANAN_DLL = ["qt6pdf.dll", "pythoncom*.dll", "PySide6/qt-plugins/platforms/qminimal.dll",
                "PySide6/qt-plugins/platforms/qoffscreen.dll", "PySide6/qt-plugins/platforms/qdirect2d.dll"]
# Must not be in the dist (paket_denetimi); the Qt plugin folders are left out with --noinclude-qt-plugins.
# numpy: comtypes/_npsupport.py imports it only after enable_numpy_interop(), which CloakPaste never calls.
PAKET_DISI = [*DISLANAN_DLL, "win32evtlog*.pyd", "PySide6/qt-plugins/imageformats/*",
              "PySide6/qt-plugins/iconengines/*", "PySide6/qt-plugins/tls/*", "numpy/*", "numpy.libs/*"]
PAKET_LISTESI = KOK / "araclar" / "paket_listesi.txt"   # 8.5 allow list of the dist's top level


def qt_cevirileri():
    """qtbase_<code>.qm for every UI language except English: Qt's own texts (OK, a text field's
    Cut/Copy/Paste) otherwise stay English in a Turkish UI (1.0.1 shipped without any .qm). A missing
    file stops the build."""
    from pasteguard import ceviri
    kaynak = ceviri.qt_ceviri_klasorleri()[0]
    dosyalar = [kaynak / f"qtbase_{kod}.qm" for kod in ceviri.diller() if kod != "en"]
    eksik = [d.name for d in dosyalar if not d.is_file()]
    if eksik:
        sys.exit(f"Qt translations missing in {kaynak}: {', '.join(eksik)}: not built")
    return dosyalar


def derle(temiz=False):
    if temiz:
        onbellegi_temizle()
    uia_sarmalayici()
    qt = qt_cevirileri()
    komut = [
        sys.executable, "-m", "nuitka", "--standalone", "--assume-yes-for-downloads",
        "--enable-plugin=pyside6",
        "--windows-console-mode=attach",   # tray: no console; --mcp: stdio pipes from Claude
        f"--output-dir={CIKTI}", f"--output-filename={AD}.exe",
        "--include-package=pasteguard",
        "--include-package=comtypes.gen",
        f"--include-data-dir={KOK / 'pasteguard' / 'diller'}=pasteguard/diller",
        f"--include-data-dir={KOK / 'pasteguard' / 'yardim'}=pasteguard/yardim",   # built-in help (5.14.6)
        f"--include-data-dir={KOK / 'pasteguard' / 'arayuz' / 'gelkansoft_tema' / 'simgeler'}"
        "=pasteguard/arayuz/gelkansoft_tema/simgeler",   # shared theme: Fluent icons + MIT notice
        "--include-qt-plugins=sensible,styles",   # windows11 style on Windows 11 (5.15.1)
        # 8.5: what "sensible" adds but CloakPaste never loads (measured 2026-10-09; PAKET_DISI checks it):
        # SVGs are drawn by QSvgRenderer into QPixmap (no image/icon file loaded), Qt's network is only
        # QLocalServer/QLocalSocket (no TLS; the license uses Python's ssl), no PDF. Only qwindows + styles stay.
        "--noinclude-qt-plugins=imageformats,iconengines,tls",
        *(f"--noinclude-dlls={desen}" for desen in DISLANAN_DLL),
        f"--include-data-files={KOK / 'pasteguard' / 'arayuz' / 'simge.svg'}=pasteguard/arayuz/simge.svg",
        f"--windows-icon-from-ico={KOK / 'araclar' / 'simge.ico'}",   # araclar/simge.py (shared frame)
        *(f"--include-data-files={d}={QT_CEVIRI_HEDEF}/{d.name}" for d in qt),
        # cryptography stays: the mcp SDK imports it (measured). License checks do not use it.
        # pywin32 stays: --mcp needs it (mcp/server/stdio.py -> mcp/os/win32/utilities.py imports pywintypes,
        # win32api, win32con, win32job on Windows). Only logging.handlers' NT event log chain is cut.
        "--nofollow-import-to=pytest,araclar,tests,win32evtlog,win32evtlogutil,numpy",
        # 8.1 [M]: complete version info (empty fields are one of the signals behind "Wacatac!ml"
        # false positives on unsigned exes)
        "--company-name=Gelkansoft", f"--product-name={AD}",
        f"--file-version={SURUM}", f"--product-version={SURUM}",
        f"--file-description={AD} - warns before sensitive data from the clipboard reaches an AI chat",
        "--copyright=Copyright (C) Gelkansoft",
        str(KOK / "giris.py"),
    ]
    print(" ".join(komut))
    # Fail now, not after a 20-minute compile, if an old dist is locked (e.g. a trial exe running).
    for eski in (CIKTI / "giris.dist", EXE.parent):
        if eski.exists():
            try:
                shutil.rmtree(eski)
            except OSError as e:
                sys.exit(f"cannot remove {eski} ({e}); close any copy started from it")
    subprocess.run(komut, check=True, cwd=KOK, env=nuitka_ortami())
    # Nuitka names the folder after the entry script; the release folder is <AD>.dist.
    (CIKTI / "giris.dist").rename(EXE.parent)
    eksik = [d.name for d in qt if not (EXE.parent / QT_CEVIRI_HEDEF / d.name).is_file()]
    if eksik:
        sys.exit(f"Qt translations not in the dist folder: {', '.join(eksik)}: not released")
    sizan = paket_denetimi(EXE.parent)
    if sizan:
        sys.exit(f"excluded files are back in the dist folder: {', '.join(sizan)}: not released")
    beklenmeyen, eksik = ust_duzey_denetimi(EXE.parent)
    if beklenmeyen or eksik:
        sys.exit(f"dist top level differs from {PAKET_LISTESI.name} (unexpected: {', '.join(beklenmeyen) or '-'}; "
                 f"missing: {', '.join(eksik) or '-'}): not released; change the list only on purpose")


def paket_denetimi(dist):
    """8.5: files kept out of the package on purpose; any of them back in the dist (a new Nuitka or PySide6
    default) stops the release."""
    return sorted(str(p.relative_to(dist)).replace("\\", "/") for desen in PAKET_DISI for p in dist.glob(desen))


def ust_duzey_denetimi(dist, liste=PAKET_LISTESI):
    """8.5: the dist's top level against the allow list, so drift in the build environment (a package someone
    installed into the shared Python) cannot enter the package unseen. Returns (unexpected, missing)."""
    satirlar = (s.strip() for s in liste.read_text(encoding="utf-8").splitlines())
    izinli = {s.casefold(): s for s in satirlar if s and not s.startswith("#")}
    var = {ad.casefold(): ad for ad in (p.name + "/" if p.is_dir() else p.name for p in dist.iterdir())}
    return sorted(var[k] for k in var.keys() - izinli.keys()), sorted(izinli[k] for k in izinli.keys() - var.keys())


DUMAN_SURE = 30  # seconds each mode may take to come up
DUMAN_ACILIS = 5  # tray starts per smoke test: an intermittent start-up crash must show up here

# faulthandler also writes HANDLED Windows exceptions ("code 0x8001010d" and other 0x8... HRESULTs, seen
# with UI Automation), so a non-empty cokme.log is no proof of a crash (proje-baslama-talimatlari.md 5.6,
# 8.2). Fatal: a named exception ("access violation", "stack overflow" ...) or an NTSTATUS error code 0xC....
_OLUMCUL = re.compile(r"Windows fatal exception: (?:code 0x[cC]|(?!code ))", re.MULTILINE)


def olumcul_kayit(metin):
    """True when cokme.log text holds a fatal record (not only handled exceptions)."""
    return bool(_OLUMCUL.search(metin))


def duman_testi(imzali):
    """The exe really starts in every mode and answers, then is closed (urunduzeltme2 rule 5:
    a trial build once crashed at start-up because of a Nuitka flag). Each run uses its own
    empty data folder, so the user's settings and the single-instance lock are not touched.
    Before signing the integrity check is expected to fail; after signing it must pass."""
    import anyio
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    with tempfile.TemporaryDirectory() as t:
        tepsi_lisans = []
        for n in range(1, DUMAN_ACILIS + 1):   # each start with its own data folder
            ortam = {**os.environ, "LOCALAPPDATA": str(Path(t) / f"tepsi{n}")}
            log = Path(t) / f"tepsi{n}" / AD / "uygulama.log"
            if n > 1:
                # the everyday state: tray only, no window open (the first start keeps the intro).
                # An exit crash only showed without a window (1.0.2, comtypes' exit hook).
                (log.parent).mkdir(parents=True)
                (log.parent / "ayarlar.json").write_text(json.dumps({"tanitim_goruldu": True, "son_surum": SURUM}),
                                                          encoding="utf-8")
            surec = subprocess.Popen([str(EXE)], env=ortam)
            try:
                son = time.time() + DUMAN_SURE
                while time.time() < son and surec.poll() is None and not (log.exists() and "license:" in log.read_text(encoding="utf-8")):
                    time.sleep(0.5)
                time.sleep(2)
                if surec.poll() is not None:
                    sys.exit(f"smoke test: tray start {n}/{DUMAN_ACILIS} exited with code {surec.returncode}: not released")
                if not (log.exists() and "started" in log.read_text(encoding="utf-8")):
                    sys.exit(f"smoke test: tray start {n}/{DUMAN_ACILIS} did not come up in time: not released")
                tepsi_lisans += re.findall(r"license: (\w+)", log.read_text(encoding="utf-8"))[-1:]
                # Closed the way the installer asks (polite WM_CLOSE, 5.6): it must end by itself
                # with 0. Killing it here hid an access violation on every exit.
                import ctypes, ctypes.wintypes
                _u32 = ctypes.windll.user32
                _qwins = []
                @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
                def _cb(hwnd, _):
                    _p = ctypes.wintypes.DWORD()
                    _u32.GetWindowThreadProcessId(hwnd, ctypes.byref(_p))
                    if _p.value == surec.pid:
                        _cls = ctypes.create_unicode_buffer(256)
                        _u32.GetClassNameW(hwnd, _cls, 256)
                        if "QWindow" in _cls.value:
                            _qwins.append(hwnd)
                    return True
                _u32.EnumWindows(_cb, 0)
                if _qwins:
                    for _h in _qwins:
                        _u32.PostMessageW(_h, 0x0010, 0, 0)
                else:
                    subprocess.run(["taskkill", "/PID", str(surec.pid)], capture_output=True, timeout=30)
                try:
                    kod = surec.wait(DUMAN_SURE)
                except subprocess.TimeoutExpired:
                    sys.exit(f"smoke test: tray start {n}/{DUMAN_ACILIS} did not close when asked: not released")
                if kod != 0:
                    sys.exit(f"smoke test: tray start {n}/{DUMAN_ACILIS} closed with code {kod:#x}: not released")
                cokme = log.parent / "cokme.log"   # faulthandler (5.6): a crash Python could not catch
                if cokme.exists() and olumcul_kayit(cokme.read_text(encoding="utf-8", errors="replace")):
                    sys.exit(f"smoke test: tray start {n}/{DUMAN_ACILIS} left a fatal crash record: not released")
            finally:
                if surec.poll() is None:
                    surec.kill()
                    surec.wait()

        kok = Path(t) / "kok"
        kok.mkdir()
        params = StdioServerParameters(command=str(EXE), args=["--mcp", "--kok", str(kok)],
                                       env={**os.environ, "LOCALAPPDATA": str(Path(t) / "mcp")})
        sonuc = {}

        async def mcp_dene():
            with anyio.fail_after(DUMAN_SURE):
                async with stdio_client(params) as (okuma, yazma):
                    async with ClientSession(okuma, yazma) as oturum:
                        await oturum.initialize()
                        sonuc["arac"] = len((await oturum.list_tools()).tools)
                        durum = await oturum.call_tool("get_protection_status", {})
                        sonuc["lisans"] = json.loads(durum.content[0].text)["license"]

        try:
            anyio.run(mcp_dene)
        except Exception as e:  # crash, timeout, protocol error: all mean "does not work"
            sys.exit(f"smoke test: MCP mode failed ({type(e).__name__}): not released")

    # Exact expectations with an empty data folder: unsigned = integrity fails, signed = plain
    # free edition. Anything else (above all "gelistirici": the exe believes it runs from source,
    # skips the integrity check and opens Pro for everyone) stops the release.
    beklenen = "ucretsiz" if imzali else "butunluk_bozuk"
    if tepsi_lisans != [beklenen] * DUMAN_ACILIS or sonuc["lisans"] != beklenen:
        sys.exit(f"smoke test ({'signed' if imzali else 'unsigned'}): license tray={tepsi_lisans} "
                 f"mcp={sonuc['lisans']}, expected {beklenen}: not released")
    print(f"smoke test ({'signed' if imzali else 'unsigned'}): tray started and closed with 0, no crash record {DUMAN_ACILIS}/{DUMAN_ACILIS}, MCP {sonuc['arac']} tools, "
          f"license {sonuc['lisans']}")


def imzala_ve_dogrula(anahtar, derleme_anahtarlari):
    duman_testi(imzali=False)   # an exe that does not start is never signed
    imzala.imzala(EXE, anahtar)
    veri = EXE.read_bytes()
    if not butunluk.dogrula(veri, SITE_KODU, derleme_anahtarlari):
        sys.exit("signature does not verify with the product's own code: not released")
    with tempfile.TemporaryDirectory() as t:
        kopya = Path(t) / "kurcali.exe"
        shutil.copy(EXE, kopya)
        bozuk = bytearray(kopya.read_bytes())
        bozuk[len(bozuk) // 3] ^= 0x01
        if butunluk.dogrula(bytes(bozuk), SITE_KODU, derleme_anahtarlari):
            sys.exit("tampered copy still verifies: not released")
    print("signature verified; tampered copy rejected")
    duman_testi(imzali=True)


KURULUM_BETIGI = KOK / "araclar" / "kurulum.iss"


def iscc():
    """Inno Setup 7 compiler: ISCC env var, else the per-user and machine install folders."""
    adaylar = [os.environ.get("ISCC", "")]
    for kok in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", ""),
                os.environ.get("ProgramFiles(x86)", "")):
        adaylar += [str(Path(kok) / "Programs" / "Inno Setup 7" / "ISCC.exe"),
                    str(Path(kok) / "Inno Setup 7" / "ISCC.exe")]
    for a in adaylar:
        if a and Path(a).is_file():
            return a
    sys.exit("Inno Setup 7 not found (set ISCC to ISCC.exe): installer not built")


def kurulum_adi(deneme):
    return f"{AD}-Setup-{SURUM}" + ("-DENEME" if deneme else "")


def kurulum(deneme):
    """Installer from the signed, verified, smoke-tested dist folder only (called after
    imzala_ve_dogrula)."""
    ad = kurulum_adi(deneme)
    # Table + full license texts from this build environment's package metadata (8.3.2).
    from araclar import ucuncu_taraf
    lisanslar = ucuncu_taraf.uret(CIKTI / "THIRD-PARTY-LICENSES.md", paket=EXE.parent)
    subprocess.run([iscc(), "/Qp", f"/DSurum={SURUM}", f"/DKaynak={EXE.parent}", f"/DCiktiAdi={ad}",
                    f"/DLisanslar={lisanslar}", f"/DSimge={KOK / 'araclar' / 'simge.ico'}",
                    f"/O{CIKTI}", str(KURULUM_BETIGI)], check=True)
    cikti = CIKTI / f"{ad}.exe"
    print(f"{cikti}\nSHA256 {hashlib.sha256(cikti.read_bytes()).hexdigest()}")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--deneme", action="store_true", help="trial build, not for release")
    a.add_argument("--temiz", action="store_true", help="trial build from an empty Nuitka module cache")
    args = a.parse_args()
    if not args.deneme:
        on_kontrol()
        derle(temiz=True)
        imzala_ve_dogrula(imzala.VARSAYILAN_ANAHTAR, urun_ayari.DERLEME)
    else:
        with tempfile.TemporaryDirectory() as t:
            pem = deneme_anahtari(Path(t))
            acik = _acik(pem)
            asil = ANAHTAR_DOSYASI.read_text(encoding="utf-8")
            # Whatever DERLEME holds (empty or the real build key), the trial build compiles the
            # throwaway key in instead; the file is restored byte for byte afterwards.
            satirlar = re.findall(r"^DERLEME = .*$", asil, re.M)
            if len(satirlar) != 1:
                sys.exit("trial build expects exactly one 'DERLEME = ...' line in urun_ayari.py")
            try:
                ANAHTAR_DOSYASI.write_text(
                    asil.replace(satirlar[0], f"DERLEME = {{{imzala.ANAHTAR_NO}: bytes.fromhex({acik.hex()!r})}}  # TRIAL"),
                    encoding="utf-8")
                derle(temiz=args.temiz)
            finally:
                ANAHTAR_DOSYASI.write_text(asil, encoding="utf-8")
            imzala_ve_dogrula(pem, {imzala.ANAHTAR_NO: acik})
        print("TRIAL BUILD: throwaway build key, not for release")
    print(f"{EXE}\nSHA256 {hashlib.sha256(EXE.read_bytes()).hexdigest()}")
    kurulum(args.deneme)


if __name__ == "__main__":
    main()
