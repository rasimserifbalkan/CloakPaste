"""Which AI site is open in a browser window, from its address bar, off the UI thread.

UI Automation calls block while the browser is busy or hung, so they run on a worker thread.
The raw address never leaves that thread: only the resulting AI id (or None) is sent back.
Results are cached per (window, title): switching tab or navigating changes the title.
"""

import gc
import logging

from PySide6.QtCore import QObject, Qt, QThread, Signal, Slot

from ..cekirdek.hedef import adres_hedefi, adres_mi

log = logging.getLogger(__name__)

_ONBELLEK_AZAMI = 64


class _Isci(QObject):
    bitti = Signal(object, bool, object)  # (key, address read?, AI id or None)

    def __init__(self):
        super().__init__()
        self._okuyucu = None
        self._adres = None
        self._kullanilamaz = False
        self._hatalar = set()

    @Slot()
    def hazirla(self):
        """Load comtypes and create the UIA client at start-up rather than on the first alert
        (loading takes ~0.5 s; a warm read takes 20-134 ms, measured in Chrome)."""
        if self._okuyucu is not None or self._kullanilamaz:
            return
        try:
            from ..sistem import adres  # comtypes generates its UIA wrapper on first import
            self._adres = adres         # set at once: the import already started COM on this thread
            adres.com_baslat()
            self._okuyucu = adres.AdresOkuyucu()
        except Exception as e:  # ImportError, OSError, COMError: fall back to window titles
            log.warning("address bar reading unavailable: %s", type(e).__name__)
            self._kullanilamaz = True

    @Slot()
    def birak(self):
        """Release the COM objects on the thread that created them. Left to the garbage
        collector they are released on the main thread after this apartment is gone, which
        crashed the process (access violation in comtypes Release, seen in the tests)."""
        self._okuyucu = None
        gc.collect()
        if self._adres is not None:   # COM was started on this thread: end it here, not at exit
            self._adres.com_bitir()
            self._adres = None

    @Slot(object)
    def oku(self, anahtar):
        hwnd, _ = anahtar
        self.hazirla()
        if self._kullanilamaz:
            self.bitti.emit(anahtar, False, None)
            return
        try:
            deger = self._okuyucu.oku(hwnd)
        except Exception as e:  # COMError, OSError: window closed, browser busy
            # Logged once per kind; the message is not logged (it could name the page).
            if type(e).__name__ not in self._hatalar:
                self._hatalar.add(type(e).__name__)
                log.warning("address bar read failed: %s", type(e).__name__)
            self.bitti.emit(anahtar, False, None)
            return
        # A non-AI address still counts as read (it overrides the title guess); free text
        # from a page field does not.
        if not adres_mi(deger):
            self.bitti.emit(anahtar, False, None)
            return
        self.bitti.emit(anahtar, True, adres_hedefi(deger))


class AdresSorgusu(QObject):
    geldi = Signal()                # a new answer is cached; the caller may re-check
    _sor = Signal(object)
    _hazirla = Signal()

    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self._onbellek = {}         # (hwnd, title) -> (read?, AI id)
        self._bekleyen = set()
        self._thread = QThread()
        self._isci = _Isci()
        self._isci.moveToThread(self._thread)
        self._sor.connect(self._isci.oku)
        self._hazirla.connect(self._isci.hazirla)
        # finished is emitted on the worker thread just before it ends: a direct connection runs
        # birak there, while its COM apartment still exists. (A queued call before quit() is
        # dropped: quit() does not drain pending events.)
        self._thread.finished.connect(self._isci.birak, Qt.ConnectionType.DirectConnection)
        self._isci.bitti.connect(self._bitti)
        self._thread.start()
        self._hazirla.emit()

    def bilinen(self, hwnd, baslik):
        """(known?, read?, AI id). Unknown keys are queued for the worker."""
        anahtar = (hwnd, baslik)
        if anahtar in self._onbellek:
            return (True, *self._onbellek[anahtar])
        if anahtar not in self._bekleyen:
            self._bekleyen.add(anahtar)
            self._sor.emit(anahtar)
        return False, False, None

    def _bitti(self, anahtar, okundu, ai):
        self._bekleyen.discard(anahtar)
        if len(self._onbellek) >= _ONBELLEK_AZAMI:
            self._onbellek.clear()
        self._onbellek[anahtar] = (okundu, ai)
        self.geldi.emit()

    def kapat(self):
        self._thread.quit()
        if not self._thread.wait(2000):
            log.warning("address worker still busy at exit")
