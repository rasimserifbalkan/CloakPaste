import hashlib
import logging
import sys
import time

from PySide6.QtCore import QLockFile, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from . import AD, ceviri, gunluk
from .arayuz.tema import tercih_uygula
from .cekirdek import ayarlar as ayar_dosyasi
from .lisans_istemcisi import lisans, urun_ayari
from .arayuz import kapanis
from .arayuz.tepsi import Denetci
from .sistem.pencere import one_gecmeye_izin_ver
from .yollar import veri_dizini

# Explicit name: run as "python -m pasteguard.main" __name__ is "__main__", outside the product
# logger, and its lines would miss the log (gunluk.kur).
log = logging.getLogger("pasteguard.main")

GOSTER = b"goster"
BAG = b"bag\n"          # + the program's arguments, one per line: an activation link (5.16.5)
_AZAMI_ILETI = 8192


def _kanal_adi(dizin):
    """Per user (per data folder): another Windows user's copy is a different instance."""
    return AD + "-" + hashlib.sha256(str(dizin).lower().encode()).hexdigest()[:16]


def _bag_var(argumanlar):
    """Started through this product's activation link (valid or not)."""
    sema = (lisans.BAGLANTI_SEMA_ONEKI + urun_ayari.SITE_KODU + ":").lower()
    return any(isinstance(a, str) and a.strip().lower().startswith(sema) for a in argumanlar)


def _ilk_ornege_haber_ver(ad, ileti=GOSTER):
    """Second start (proje-baslama-talimatlari.md 5.3): ask the running instance to bring its
    window forward, or hand it the activation link. Returns False when no instance answered."""
    soket = QLocalSocket()
    soket.connectToServer(ad)
    if not soket.waitForConnected(1000):
        return False
    one_gecmeye_izin_ver()   # the running copy is in the background; the user just started this one
    soket.write(ileti)
    # Done means bytesToWrite() == 0, not waitForBytesWritten's return value: in two products that
    # returned False about 2 % of the time with bytes still queued, and the process exited on them.
    son = time.monotonic() + 2
    while soket.bytesToWrite() > 0 and time.monotonic() < son:
        soket.waitForBytesWritten(100)
    yazildi = soket.bytesToWrite() == 0
    soket.disconnectFromServer()
    if soket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
        soket.waitForDisconnected(1000)
    if not yazildi:
        log.warning("second start: message to the running copy not written")
    return yazildi


def main():
    dizin = veri_dizini()
    # The log holds finding types and counts only, never clipboard text (see CLAUDE.md).
    gunluk.kur(dizin / "uygulama.log")
    gunluk.cokme_kancalari(dizin / "cokme.log")
    try:
        kod = _calistir(dizin)
    except Exception:
        gunluk.cikis("hata")
        raise
    if not gunluk.cikis_yazildi():
        # every quit() goes through a reason; a quit without one is a gap to find, not to hide
        log.warning("exit without a recorded reason")
    return kod


def _calistir(dizin):
    uygulama = QApplication(sys.argv)
    uygulama.setOrganizationName(AD)
    uygulama.setApplicationName(AD)
    uygulama.setQuitOnLastWindowClosed(False)
    tercih, _ = ayar_dosyasi.oku_tercih(dizin / "ayarlar.json")
    tercih_uygula(uygulama, tercih.tema)
    dil = ceviri.dil_sec(tercih.dil)
    ceviri.arayuz_dili(uygulama, dil)   # texts, number/date locale and Qt's texts in the app's language

    argumanlar = sys.argv[1:]
    # 5.16.5 [M]: only a link that verifies (this product, signed key) does anything; any other is
    # ignored without a message (another site can trigger the scheme too). Never activates by itself.
    anahtar = lisans.baglanti_anahtari(argumanlar, urun_ayari.URUN)
    ad = _kanal_adi(dizin)
    kilit = QLockFile(str(dizin / "calisiyor.lock"))
    if not kilit.tryLock(100):
        if anahtar is not None:
            _ilk_ornege_haber_ver(ad, BAG + "\n".join(argumanlar).encode("utf-8"))
        elif not _bag_var(argumanlar) and not _ilk_ornege_haber_ver(ad):
            QMessageBox.information(None, AD, ceviri.D("hata.zaten_calisiyor"))
        gunluk.cikis("tek_ornek")
        return 0
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.critical(None, AD, ceviri.D("hata.tepsi_yok"))
        gunluk.cikis("hata")
        return 1
    denetci = Denetci(dizin)
    dinleyiciler = kapanis.kur(uygulama)   # noqa: F841 - lives until exec() returns
    kanal = QLocalServer(uygulama)
    QLocalServer.removeServer(ad)   # a crashed instance may have left the name behind
    if kanal.listen(ad):
        kanal.newConnection.connect(lambda: _mesaj_al(kanal, denetci))
    else:
        log.warning("single-instance channel unavailable: %s", kanal.errorString())
    log.info("started")
    if anahtar is not None:
        QTimer.singleShot(0, lambda: denetci.anahtar_bagi(anahtar))
    return uygulama.exec()


def ileti_isle(ileti, denetci):
    """A message from a second start. The link is verified again here: anything on this machine can
    connect to the channel."""
    if ileti == GOSTER:
        denetci.one_getir()
    elif ileti.startswith(BAG):
        anahtar = lisans.baglanti_anahtari(ileti[len(BAG):].decode("utf-8", "replace").split("\n"), urun_ayari.URUN)
        if anahtar is not None:
            denetci.anahtar_bagi(anahtar)


def _mesaj_al(kanal, denetci):
    soket = kanal.nextPendingConnection()
    if soket is None:
        return
    tampon = bytearray()

    def oku():
        tampon.extend(bytes(soket.readAll()))
        if len(tampon) > _AZAMI_ILETI:
            soket.abort()

    def bitti():
        oku()
        if len(tampon) <= _AZAMI_ILETI:
            ileti_isle(bytes(tampon), denetci)
        soket.deleteLater()
    soket.readyRead.connect(oku)
    soket.disconnected.connect(bitti)


if __name__ == "__main__":
    sys.exit(main())
