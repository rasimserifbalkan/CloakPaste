"""Local rotating log (proje-baslama-talimatlari.md 5.6): 1 MB x 3 backups in the data folder.

What goes in: event names, finding types and counts, technical status. Never clipboard text,
file contents, paths from the user's files, license keys or any captured value (CLAUDE.md).
Nothing is ever sent anywhere; "Open log folder" only shows the folder to the user.

5.6 [M]: every exit and every crash leaves a trace ("it closed by itself" has no other evidence):
unhandled exceptions (type + file:line, no message), fatal crashes (faulthandler, separate file) and
one "cikis sebep=..." line per exit.
"""

import faulthandler
import logging
import sys
import threading
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

BOYUT = 1024 * 1024
YEDEK = 3
BICIM = "%(asctime)s %(levelname)s %(name)s: %(message)s"

SEBEPLER = ("tepsi_menusu", "pencere_menusu", "kurulum", "oturum_kapanisi", "tek_ornek", "hata")

_cikis_log = logging.getLogger("pasteguard.cikis")
_hata_log = logging.getLogger("pasteguard.hata")
_cikis_yazildi = False
_cokme_dosyasi = None   # faulthandler writes to this handle on a fatal crash; kept open for the process


URUN = "pasteguard"   # every product logger is pasteguard.* (getLogger(__name__) or an explicit name)


def kur(dosya):
    """Route the product's own loggers to `dosya` (rotating). Called once per process: the tray app
    writes uygulama.log, the MCP server mcp.log.

    The handler is on the product logger, not the root, and does not propagate: third-party loggers
    (comtypes, mcp, Qt) never reach the file, at any level. comtypes wrote its module and cache paths
    there, the Windows user name in them (5.6 [M]); a level alone does not help, a WARNING can carry a
    path too. Their warnings go to Python's last-resort handler (stderr), never to the file."""
    dosya.parent.mkdir(parents=True, exist_ok=True)
    isleyici = RotatingFileHandler(dosya, maxBytes=BOYUT, backupCount=YEDEK, encoding="utf-8")
    isleyici.setFormatter(logging.Formatter(BICIM))
    urun = logging.getLogger(URUN)
    urun.handlers[:] = [isleyici]
    urun.setLevel(logging.INFO)
    urun.propagate = False
    return isleyici


def birak(isleyici):
    """Undo kur() (tests): the handler is closed and product records propagate again."""
    urun = logging.getLogger(URUN)
    urun.removeHandler(isleyici)
    urun.propagate = True
    isleyici.close()


def iz(tur, yigin):
    """Exception type and the frames as file name:line in function. The message and the source
    line are left out: either can carry a path or a captured value."""
    satirlar = [f"  {Path(k.filename).name}:{k.lineno} in {k.name}" for k in traceback.extract_tb(yigin)]
    return "\n".join([tur.__name__, *satirlar])


def _istisna(tur, deger, yigin):
    if issubclass(tur, KeyboardInterrupt):
        sys.__excepthook__(tur, deger, yigin)
        return
    _hata_log.error("unhandled exception: %s", iz(tur, yigin))


def _is_parcacigi_istisnasi(args):
    if args.exc_type is SystemExit:
        return
    ad = args.thread.name if args.thread is not None else "?"
    _hata_log.error("unhandled exception in thread %s: %s", ad, iz(args.exc_type, args.exc_traceback))


def cokme_kancalari(cokme_dosyasi):
    """Install at start-up, after kur(): exceptions nobody caught go to the log, crashes Python
    cannot catch (access violation, fatal error) go to `cokme_dosyasi` via faulthandler."""
    global _cokme_dosyasi
    sys.excepthook = _istisna
    threading.excepthook = _is_parcacigi_istisnasi
    cokme_dosyasi.parent.mkdir(parents=True, exist_ok=True)
    if _cokme_dosyasi is not None:
        faulthandler.disable()
        _cokme_dosyasi.close()
    _cokme_dosyasi = open(cokme_dosyasi, "a", encoding="utf-8")
    faulthandler.enable(file=_cokme_dosyasi)


def cikis(sebep):
    """One "cikis sebep=..." line per process; the first reason wins (a menu exit is followed by
    Qt's own quit, a session end by aboutToQuit)."""
    global _cikis_yazildi
    if sebep not in SEBEPLER:
        raise ValueError(sebep)
    if _cikis_yazildi:
        return
    _cikis_yazildi = True
    _cikis_log.info("cikis sebep=%s", sebep)


def cikis_yazildi():
    return _cikis_yazildi
