"""5.16.5 [M] one-click activation: the e-mail link fills the License page, it never activates by
itself, anything that does not verify is ignored without a message, a second start hands the link to
the running copy, and the key never reaches the log."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import logging  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import winreg  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtCore import QLockFile, QPoint  # noqa: E402
from PySide6.QtNetwork import QLocalServer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pasteguard import AD, ceviri  # noqa: E402
from pasteguard import main as ana  # noqa: E402
from pasteguard.arayuz import tepsi  # noqa: E402
from pasteguard.arayuz.ayarlar_penceresi import LISANS_SAYFASI  # noqa: E402
from pasteguard.lisans_istemcisi import etkinlestirme, urun_ayari  # noqa: E402
from pasteguard.sistem import derleme, makine  # noqa: E402
from pasteguard.sistem.lisans_deposu import LisansDeposu  # noqa: E402
from pasteguard.sistem.pencere import OnPlan  # noqa: E402
from tests.lisans_yardimci import cift, pg1  # noqa: E402

KOK = Path(__file__).resolve().parent.parent
URUN_OZEL, URUN_ACIK = cift()
ANAHTAR = pg1(URUN_OZEL)
SEMA = "gelkansoft-" + urun_ayari.SITE_KODU
BAG = f"{SEMA}://etkinlestir?anahtar={ANAHTAR}"
TEST_SAAT = r"Software\Gelkansoft\PasteGuardTest"


@pytest.fixture
def ortam(tmp_path, monkeypatch, caplog):
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ceviri.yukle("tr")
    monkeypatch.setattr(urun_ayari, "URUN", URUN_ACIK)
    monkeypatch.setattr(derleme, "derlenmis", lambda: True)
    monkeypatch.setattr(LisansDeposu, "butunluk_tamam", lambda self: True)
    monkeypatch.setattr(etkinlestirme, "ADRES", "http://127.0.0.1:9/v1")   # nothing may call out
    monkeypatch.setattr(makine, "_SAAT", TEST_SAAT)
    monkeypatch.setattr(tepsi, "on_plan", lambda: OnPlan(r"C:\x\Code.exe", "x", 0))
    caplog.set_level(logging.INFO)
    d = tepsi.Denetci(tmp_path)
    son = time.time() + 15
    while not (d._lisans.durum() is not None and d._lisans.bosta()) and time.time() < son:   # first decision
        app.processEvents()
        time.sleep(0.02)
    assert d._lisans.durum() is not None
    girilen = []
    d._lisans.anahtar_gir = lambda anahtar: girilen.append(anahtar)   # activation = this call
    yield app, d, girilen, caplog
    d._adres.kapat()
    if d._pencere is not None:
        d._pencere.close()
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_SAAT)
    except FileNotFoundError:
        pass


def test_gecerli_bag_pencereyi_doldurur_etkinlestirmez(ortam):
    app, d, girilen, caplog = ortam
    ana.ileti_isle(ana.BAG + BAG.encode(), d)
    app.processEvents()
    p = d._pencere
    assert p is not None
    p.move(-4000, -4000)
    assert p.isVisible() and p._yigin.currentIndex() == LISANS_SAYFASI
    assert p._anahtar_alani.isVisibleTo(p) and p._anahtar.text() == ANAHTAR
    assert girilen == []                                        # the user presses Activate, not the link
    kayitlar = "\n".join(k.getMessage() for k in caplog.records)
    assert "etkinlestirme_bagi alindi" in kayitlar and ANAHTAR not in kayitlar
    assert ANAHTAR.split("-")[-1] not in kayitlar

    p._anahtar_gonder()                                         # the user's click is what activates
    assert girilen == [ANAHTAR]


@pytest.mark.parametrize("bozuk", [
    # tampered: the second-to-last character always carries signature bits. (Changing the last two was a
    # no-op in 5.8 % of random keys, measured over 2000: the last base32 character is partly padding.)
    f"{SEMA}://etkinlestir?anahtar={ANAHTAR[:-2]}{'A' if ANAHTAR[-2] != 'A' else 'B'}{ANAHTAR[-1]}",
    f"gelkansoft-baskaurun://etkinlestir?anahtar={ANAHTAR}",                                  # other product
    f"{SEMA}://sil?anahtar={ANAHTAR}",                                                       # other action
    f"{SEMA}://etkinlestir?anahtar={ANAHTAR}&x=1",                                           # extra parameter
    f"{SEMA}://etkinlestir?anahtar={ANAHTAR}#x",
    "",
])
def test_bozuk_bag_yok_sayilir(ortam, bozuk):
    app, d, girilen, caplog = ortam
    ana.ileti_isle(ana.BAG + bozuk.encode(), d)
    app.processEvents()
    assert d._pencere is None and girilen == []                 # no window, no message box
    assert "etkinlestirme_bagi" not in "\n".join(k.getMessage() for k in caplog.records)


def test_bag_disi_ileti_yok_sayilir(ortam):
    app, d, girilen, _ = ortam
    ana.ileti_isle(b"baska\n" + BAG.encode(), d)
    ana.ileti_isle(b"x" * 100, d)
    assert d._pencere is None and girilen == []


def test_pro_iken_yalniz_sayfa_acilir(ortam, monkeypatch):
    app, d, girilen, _ = ortam
    import dataclasses
    from pasteguard.lisans_istemcisi.lisans import Durum
    monkeypatch.setattr(d, "_lisans_son", (dataclasses.replace(d._lisans_son[0], durum=Durum.PRO), None))
    d.anahtar_bagi(ANAHTAR)
    d._pencere.move(-4000, -4000)
    assert d._pencere._yigin.currentIndex() == LISANS_SAYFASI and d._pencere._anahtar.text() == ""
    assert girilen == []


def _ikinci_ornek(tmp_path, argumanlar):
    """Run a second start (child process, test product key) while this test holds the lock and the
    channel; returns (exit code, bytes the running copy received)."""
    app = QApplication.instance() or QApplication([])
    veri = tmp_path / AD
    veri.mkdir()
    kilit = QLockFile(str(veri / "calisiyor.lock"))
    assert kilit.tryLock(100)
    kanal = QLocalServer()
    QLocalServer.removeServer(ana._kanal_adi(veri))
    assert kanal.listen(ana._kanal_adi(veri))
    alinan = bytearray()

    def baglandi():
        s = kanal.nextPendingConnection()
        s.readyRead.connect(lambda: alinan.extend(bytes(s.readAll())))
    kanal.newConnection.connect(baglandi)
    kod = ("import sys; from pasteguard.lisans_istemcisi import urun_ayari; "
           f"urun_ayari.URUN = bytes.fromhex('{URUN_ACIK.hex()}'); "
           f"sys.argv = ['CloakPaste.exe'] + {argumanlar!r}; "
           "from pasteguard.main import main; sys.exit(main())")
    ortam = {**os.environ, "LOCALAPPDATA": str(tmp_path), "QT_QPA_PLATFORM": "offscreen"}
    try:
        s = subprocess.Popen([sys.executable, "-c", kod], cwd=KOK, env=ortam)
        son = time.time() + 60
        while s.poll() is None and time.time() < son:
            app.processEvents()
            time.sleep(0.02)
        if s.poll() is None:
            s.kill()
        for _ in range(20):
            app.processEvents()
        return s.wait(10), bytes(alinan), (veri / "uygulama.log").read_text(encoding="utf-8")
    finally:
        kanal.close()
        kilit.unlock()


def test_ikinci_ornek_bagi_iletir(tmp_path):
    kod, alinan, gunluk = _ikinci_ornek(tmp_path, [BAG])
    assert kod == 0 and alinan == ana.BAG + BAG.encode()
    assert "cikis sebep=tek_ornek" in gunluk and ANAHTAR not in gunluk


def test_ikinci_ornek_bozuk_bagla_sessiz(tmp_path):
    """Invalid link: nothing is sent (not even "show"), no message box (the child would hang on it
    offscreen), the second start just ends."""
    kod, alinan, gunluk = _ikinci_ornek(tmp_path, [BAG[:-3] + "AAA"])
    assert kod == 0 and alinan == b"" and "cikis sebep=tek_ornek" in gunluk


def test_tek_ornek_borusu_100_tur(tmp_path, monkeypatch):
    """Two products lost messages on this pipe (~2 %): the sender trusted waitForBytesWritten's return and
    was gone before the bytes were written. A child process sends 100 messages in a row, each socket
    dropped at once as a second start does when it exits; the running copy's real handler
    (_mesaj_al, readyRead + disconnected, no waitForReadyRead) must receive every one intact."""
    app = QApplication.instance() or QApplication([])
    ad = ana._kanal_adi(tmp_path)
    alinan = []
    monkeypatch.setattr(ana, "ileti_isle", lambda ileti, denetci: alinan.append(ileti))
    kanal = QLocalServer()
    QLocalServer.removeServer(ad)
    assert kanal.listen(ad)
    kanal.newConnection.connect(lambda: ana._mesaj_al(kanal, None))
    kod = ("import sys; from PySide6.QtCore import QCoreApplication; from pasteguard import main as m; "
           "app = QCoreApplication([]); "
           f"ok = sum(bool(m._ilk_ornege_haber_ver({ad!r}, m.BAG + (str(i) * 40).encode())) for i in range(100)); "
           "print(ok)")
    try:
        s = subprocess.Popen([sys.executable, "-c", kod], cwd=KOK, stdout=subprocess.PIPE, text=True)
        son = time.time() + 120
        while (s.poll() is None or len(alinan) < 100) and time.time() < son:
            app.processEvents()
            time.sleep(0.005)
        gonderen = s.communicate(timeout=10)[0].strip()
    finally:
        kanal.close()
    beklenen = [ana.BAG + (str(i) * 40).encode() for i in range(100)]
    assert gonderen == "100"
    assert sorted(alinan) == sorted(beklenen), f"{len(alinan)}/100 received"


def test_dolu_alan_gorunur(ortam):
    """Installed 1.0.1 showed it: the filled key field sat below the Pro table, out of view. After the
    link the page scrolls so the field (and its Activate button) is on screen, even in a small window."""
    app, d, girilen, _ = ortam
    d._ayarlari_ac(LISANS_SAYFASI)
    p = d._pencere
    p.move(-4000, -4000)
    p.resize(700, 480)
    for _ in range(5):
        app.processEvents()
    d.anahtar_bagi(ANAHTAR)
    for _ in range(10):
        app.processEvents()
    sayfa = p._lisans_sayfa
    ust = p._anahtar_alani.mapTo(sayfa.viewport(), QPoint(0, 0)).y()
    alt = ust + p._anahtar_alani.height()
    assert 0 <= ust and alt <= sayfa.viewport().height(), (ust, alt, sayfa.viewport().height())
    assert p._anahtar.text() == ANAHTAR and girilen == []
