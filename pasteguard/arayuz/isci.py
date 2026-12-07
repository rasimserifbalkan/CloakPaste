"""Detection off the UI thread: a 1 MB copy takes ~0.7 s to scan."""

import logging
import traceback

from PySide6.QtCore import QThread, Signal

from ..cekirdek.tespit import tespit

log = logging.getLogger(__name__)


class TespitIscisi(QThread):
    bitti = Signal(int, str, list)  # (job id, text, findings)
    hata = Signal(int)              # job id; details are in the log

    def __init__(self, kimlik, metin, kurallar, ebeveyn=None):
        super().__init__(ebeveyn)
        self._kimlik = kimlik
        self._metin = metin
        self._kurallar = kurallar

    def run(self):
        try:
            bulgular = tespit(self._metin, self._kurallar)
        except Exception as e:
            # The exception message may quote clipboard text (e.g. int() on a value), so
            # only the type and the stack frames are logged, never str(e).
            log.error("tespit failed: %s\n%s", type(e).__name__, "".join(traceback.format_tb(e.__traceback__)))
            self.hata.emit(self._kimlik)
            return
        self.bitti.emit(self._kimlik, self._metin, bulgular)
