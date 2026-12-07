"""5.6 [M]: every exit writes "cikis sebep=...", every unhandled exception and fatal crash leaves a
trace, and none of it carries the exception message (it can hold a path or a captured value)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import logging  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtCore import QLockFile  # noqa: E402
from PySide6.QtNetwork import QLocalServer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pasteguard import AD, ceviri, gunluk  # noqa: E402
from pasteguard import main as ana  # noqa: E402
from pasteguard.arayuz import kapanis, tepsi  # noqa: E402
from pasteguard.sistem.oturum import (ENDSESSION_CLOSEAPP, WM_CLOSE, WM_ENDSESSION, adres, kapat_istegi,  # noqa: E402
                                       mesaj_yap, oturum_sonu)
from pasteguard.sistem.pencere import OnPlan  # noqa: E402
from araclar import derle  # noqa: E402

KOK = Path(__file__).resolve().parent.parent
SIR = "sk-ant-api03-GIZLIDEGER"


@pytest.fixture
def cikis(monkeypatch, caplog):
    """Fresh exit state, quit() recorded instead of run, log lines captured."""
    monkeypatch.setattr(gunluk, "_cikis_yazildi", False)
    kapandi = []
    monkeypatch.setattr(QApplication, "quit", staticmethod(lambda: kapandi.append(1)))
    caplog.set_level(logging.INFO)
    return kapandi, caplog


def _satirlar(caplog):
    return [k.getMessage() for k in caplog.records if k.name == "pasteguard.cikis"]


def test_sebep_bir_kez_yazilir_ve_liste_disi_reddedilir(cikis):
    _, caplog = cikis
    gunluk.cikis("tepsi_menusu")
    gunluk.cikis("oturum_kapanisi")          # Qt's own quit after a menu exit: no second line
    assert _satirlar(caplog) == ["cikis sebep=tepsi_menusu"]
    with pytest.raises(ValueError):
        gunluk.cikis("baska")


def test_pencere_mesajindan_sebep():
    for kod, w, l, sebep, kapat in ((WM_ENDSESSION, 1, 0, "oturum_kapanisi", False),
                                    (WM_ENDSESSION, 1, ENDSESSION_CLOSEAPP, "kurulum", False),
                                    (WM_ENDSESSION, 0, 0, None, False),   # the session end was cancelled
                                    (WM_CLOSE, 0, 0, None, True),
                                    (0x0200, 0, 0, None, False)):
        msg = mesaj_yap(kod, w, l)
        assert (oturum_sonu(adres(msg)), kapat_istegi(adres(msg))) == (sebep, kapat)


def test_dinleyici_kurulum_ve_oturum(cikis):
    kapandi, caplog = cikis
    QApplication.instance() or QApplication([])
    d = kapanis.KapanisDinleyici()
    msg = mesaj_yap(WM_CLOSE)
    assert d.nativeEvent(b"windows_generic_MSG", adres(msg)) == (True, 0)
    assert kapandi == [1] and _satirlar(caplog) == ["cikis sebep=kurulum"]
    d.deleteLater()

    s = kapanis.OturumSuzgeci()
    for lparam, sebep in ((0, "oturum_kapanisi"), (ENDSESSION_CLOSEAPP, "kurulum")):
        gunluk._cikis_yazildi = False
        msg = mesaj_yap(WM_ENDSESSION, 1, lparam)
        assert s.nativeEventFilter(b"windows_generic_MSG", adres(msg)) == (False, 0)   # Qt quits by itself
        assert _satirlar(caplog)[-1] == f"cikis sebep={sebep}"
    msg = mesaj_yap(WM_CLOSE)                  # a user closing a normal window is not an exit
    gunluk._cikis_yazildi = False
    s.nativeEventFilter(b"windows_generic_MSG", adres(msg))
    assert kapandi == [1] and not gunluk.cikis_yazildi()


def test_tepsi_ve_pencere_menusu(cikis, tmp_path, monkeypatch):
    kapandi, caplog = cikis
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ceviri.yukle("tr")
    monkeypatch.setattr(tepsi, "on_plan", lambda: OnPlan(r"C:\x\Code.exe", "x", 0))
    d = tepsi.Denetci(tmp_path)
    try:
        cik = next(a for a in d._menu.actions() if a.text() == ceviri.D("menu.cikis"))
        cik.trigger()
        assert kapandi == [1] and _satirlar(caplog) == ["cikis sebep=tepsi_menusu"]

        gunluk._cikis_yazildi = False
        d._ayarlari_ac(0)
        d._pencere.move(-4000, -4000)
        d._pencere.cikis_istendi.emit()
        assert kapandi == [1, 1] and _satirlar(caplog)[-1] == "cikis sebep=pencere_menusu"
    finally:
        d._adres.kapat()
        if d._pencere is not None:
            d._pencere.close()


def test_acilista_hata(cikis, tmp_path, monkeypatch):
    _, caplog = cikis
    monkeypatch.setattr(ana, "veri_dizini", lambda: tmp_path)
    monkeypatch.setattr(gunluk, "kur", lambda dosya: None)            # keep caplog's handler
    monkeypatch.setattr(gunluk, "cokme_kancalari", lambda dosya: None)

    def patla(dizin):
        raise RuntimeError(SIR)
    monkeypatch.setattr(ana, "_calistir", patla)
    with pytest.raises(RuntimeError):
        ana.main()
    assert _satirlar(caplog) == ["cikis sebep=hata"]


def test_yakalanmayan_istisna_mesajsiz_gunluge(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    caplog.set_level(logging.INFO)
    gunluk.cokme_kancalari(tmp_path / "cokme.log")
    try:
        try:
            raise ValueError(SIR)
        except ValueError:
            sys.excepthook(*sys.exc_info())

        def is_():
            raise KeyError(SIR)
        t = threading.Thread(target=is_, name="isci-test")
        t.start()
        t.join()
    finally:
        import faulthandler
        faulthandler.disable()
        gunluk._cokme_dosyasi.close()
        gunluk._cokme_dosyasi = None
    hatalar = [k.getMessage() for k in caplog.records if k.name == "pasteguard.hata"]
    assert len(hatalar) == 2
    assert "ValueError" in hatalar[0] and "test_kapanis.py:" in hatalar[0]
    assert "KeyError" in hatalar[1] and "isci-test" in hatalar[1]
    assert all(SIR not in h and "GIZLI" not in h for h in hatalar)


def test_olumcul_cokme_dosyaya(tmp_path):
    """A real access violation in a child process: faulthandler writes it to cokme.log."""
    kod = ("from pathlib import Path; from pasteguard import gunluk; import ctypes; "
           f"d = Path(r'{tmp_path}'); gunluk.kur(d / 'uygulama.log'); gunluk.cokme_kancalari(d / 'cokme.log'); "
           "ctypes.string_at(0)")
    s = subprocess.run([sys.executable, "-c", kod], cwd=KOK, capture_output=True, timeout=60)
    assert s.returncode != 0
    metin = (tmp_path / "cokme.log").read_text(encoding="utf-8", errors="replace")
    assert "access violation" in metin


def test_ikinci_ornek_sebep_yazar(tmp_path):
    """The second start hands over to the running instance (here: this test holds the lock and the
    channel) and exits with "tek_ornek"."""
    app = QApplication.instance() or QApplication([])
    veri = tmp_path / AD                                   # veri_dizini() is LOCALAPPDATA / AD
    veri.mkdir()
    kilit = QLockFile(str(veri / "calisiyor.lock"))
    assert kilit.tryLock(100)
    kanal = QLocalServer()
    QLocalServer.removeServer(ana._kanal_adi(veri))
    assert kanal.listen(ana._kanal_adi(veri))
    ortam = {**os.environ, "LOCALAPPDATA": str(tmp_path), "QT_QPA_PLATFORM": "offscreen"}
    try:
        s = subprocess.Popen([sys.executable, "-m", "pasteguard.main"], cwd=KOK, env=ortam)
        son = time.time() + 60
        while s.poll() is None and time.time() < son:
            app.processEvents()
            time.sleep(0.02)
        if s.poll() is None:
            s.kill()
        assert s.wait(10) == 0
    finally:
        kanal.close()
        kilit.unlock()
    assert "cikis sebep=tek_ornek" in (veri / "uygulama.log").read_text(encoding="utf-8")


def test_comtypes_gunluge_yol_yazmaz_ve_urun_disina_yazmaz(tmp_path):
    """5.6 [M] (installed 1.0.2 showed it): comtypes logged its module and cache paths at INFO, the
    Windows user name in them, and in the exe created %APPDATA%/Python/Python3xx/comtypes_cache. The
    real import path runs in a child: the log carries no path, the cache is in the product's data
    folder, and nothing appears under APPDATA."""
    yerel, dolasan = tmp_path / "yerel", tmp_path / "dolasan"
    yerel.mkdir()
    dolasan.mkdir()
    kod = ("from pathlib import Path; import os, comtypes; from pasteguard import gunluk; "
           "from pasteguard.yollar import veri_dizini; gunluk.kur(veri_dizini() / 'uygulama.log'); "
           "from pasteguard.sistem import adres; import comtypes.gen, comtypes.client; "
           "print(comtypes.gen.__path__[0]); print(comtypes.client.gen_dir)")
    s = subprocess.run([sys.executable, "-c", kod], cwd=KOK, capture_output=True, text=True, timeout=120,
                       env={**os.environ, "LOCALAPPDATA": str(yerel), "APPDATA": str(dolasan)})
    assert s.returncode == 0, s.stderr[-800:]
    onbellek = yerel / AD / "comtypes_cache"
    ilk, gen_dir = s.stdout.split()
    assert Path(ilk) == onbellek and Path(gen_dir) == onbellek and onbellek.is_dir()
    assert not any(dolasan.iterdir())                                  # nothing outside the product
    metin = (yerel / AD / "uygulama.log").read_text(encoding="utf-8")
    assert r"\Users" not in metin and "comtypes_cache" not in metin and "comtypes" not in metin


YOL = r"C:\Users\ornek.kisi\AppData\Local\gizli-klasor\dosya.txt"


def test_ucuncu_taraf_kaydediciler_dosyaya_ulasmaz(tmp_path):
    """5.6 [M]: the file handler sits on the product logger, not the root, and does not propagate.
    Third-party loggers write lines carrying a user path at every level; none reaches the file,
    while the product's own line does (the counter-check that the file is really written)."""
    kod = ("import logging; from pathlib import Path; from pasteguard import gunluk; "
           f"gunluk.kur(Path(r'{tmp_path}') / 'uygulama.log'); yol = {YOL!r}; "
           "logging.getLogger('comtypes').info(yol); logging.getLogger('comtypes.client').warning(yol); "
           "logging.getLogger('pydivert').error(yol); logging.getLogger('PySide6').critical(yol); "
           "logging.getLogger('mcp.server').warning(yol); logging.warning(yol); logging.getLogger().error(yol); "
           "logging.getLogger('pasteguard.test').info('kendi satirim')")
    s = subprocess.run([sys.executable, "-c", kod], cwd=KOK, capture_output=True, text=True, timeout=60)
    assert s.returncode == 0, s.stderr[-800:]
    metin = (tmp_path / "uygulama.log").read_text(encoding="utf-8")
    assert "pasteguard.test: kendi satirim" in metin
    assert "ornek.kisi" not in metin and r"\Users" not in metin and "gizli-klasor" not in metin


def test_uia_yukluyken_kapanis_cokmez(tmp_path):
    """Every exit with the UIA reader loaded crashed (0xC0000005, 3/3): comtypes' exit hook called
    CoUninitialize on the main thread, whose COM/OLE is Qt's. The real tray app (the real Windows
    platform: offscreen Qt does not start OLE the same way), no window open, polite close; it must
    end with 0 and an empty crash file."""
    import json
    from pasteguard import SURUM
    veri = tmp_path / AD
    veri.mkdir()
    (veri / "ayarlar.json").write_text(json.dumps({"tanitim_goruldu": True, "son_surum": SURUM}), encoding="utf-8")
    ortam = {**os.environ, "LOCALAPPDATA": str(tmp_path)}
    ortam.pop("QT_QPA_PLATFORM", None)
    s = subprocess.Popen([sys.executable, "-m", "pasteguard.main"], cwd=KOK, env=ortam)
    try:
        gunluk_dosyasi = veri / "uygulama.log"
        son = time.time() + 60
        while time.time() < son and not (gunluk_dosyasi.exists() and "started" in gunluk_dosyasi.read_text(encoding="utf-8")):
            time.sleep(0.2)
        time.sleep(3)   # the UIA worker loads comtypes and creates its client at start-up
        subprocess.run(["taskkill", "/PID", str(s.pid)], capture_output=True, timeout=30)
        kod = s.wait(30)
    finally:
        if s.poll() is None:
            s.kill()
    cokme = veri / "cokme.log"
    assert kod == 0, f"exit code {kod:#x}"
    # handled COM exceptions (0x8...) may be recorded by faulthandler; only a fatal record counts
    assert not cokme.exists() or not derle.olumcul_kayit(cokme.read_text(encoding="utf-8", errors="replace"))
    assert "cikis sebep=kurulum" in gunluk_dosyasi.read_text(encoding="utf-8")


@pytest.mark.parametrize("metin,olumcul", [
    ("Windows fatal exception: access violation\n", True),
    ("Windows fatal exception: stack overflow\n", True),
    ("Windows fatal exception: code 0xc0000409\n", True),
    ("Windows fatal exception: code 0x8001010d\n", False),    # handled HRESULT (UI Automation)
    ("Windows fatal exception: code 0xe06d7363\n", False),    # C++ exception, usually caught
    ("", False),
])
def test_cokme_kaydi_yalniz_olumcul_sayilir(metin, olumcul):
    """faulthandler on Windows also writes handled exceptions (proje-baslama-talimatlari.md 5.6, 8.2):
    a non-empty cokme.log is no crash by itself; the smoke test decides on fatal records."""
    assert derle.olumcul_kayit(metin) is olumcul
