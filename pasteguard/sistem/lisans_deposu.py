"""License state on disk and in the registry, for the tray app and the MCP server (no Qt).

The license file (urun_ayari.LISANS_DOSYASI) holds the key, the certificate and the refusal reason; the
latest clock value lives in the file and in HKCU, the larger one counts. Only the tray app
writes the file; the MCP server only reads it (and raises the registry clock).
"""

import logging
import os
import time

from ..cekirdek import butunluk
from ..lisans_istemcisi import lisans, urun_ayari
from ..lisans_istemcisi.lisans import LisansDosyasi
from . import derleme, makine

log = logging.getLogger(__name__)


class LisansDeposu:
    def __init__(self, yol=None):
        """yol: the license file; urun_ayari.LISANS_DOSYASI unless a test passes its own."""
        self.yol = yol or urun_ayari.LISANS_DOSYASI
        self.anahtarlar = lisans.Anahtarlar(urun_ayari.URUN, dict(urun_ayari.ETKINLESTIRME))
        self._makine = None
        self._butunluk = None

    def makine(self):
        """Machine digest, or None when MachineGuid cannot be read."""
        if self._makine is None:
            try:
                self._makine = lisans.makine_ozeti(makine.guid())
            except makine.MakineHatasi as e:
                log.warning("%s", e)
                return None
        return self._makine

    def butunluk_tamam(self):
        """Checked once per process. From source there is no exe of ours to check."""
        if self._butunluk is None:
            if not derleme.derlenmis():
                self._butunluk = True
            else:
                try:
                    veri = derleme.exe_yolu().read_bytes()
                except OSError as e:
                    log.warning("exe unreadable: %s", type(e).__name__)
                    veri = b""
                self._butunluk = butunluk.dogrula(veri, urun_ayari.SITE_KODU, urun_ayari.DERLEME)
                if not self._butunluk:
                    log.warning("integrity check failed")
        return self._butunluk

    def oku(self):
        try:
            d = LisansDosyasi.coz(self.yol.read_text(encoding="utf-8"))
        except FileNotFoundError:
            d = LisansDosyasi()
        except (OSError, UnicodeDecodeError) as e:
            log.warning("license file unreadable: %s", type(e).__name__)
            d = LisansDosyasi()
        d.son_zaman = max(d.son_zaman, makine.son_zaman_oku())
        return d

    def yaz(self, d, sifirla=False):
        """sifirla: d.son_zaman is a new certificate's v (signed server time) and replaces both copies,
        even when smaller (etkinlestirme-protokolu.md 5). Every other write only moves forward."""
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = self.yol.with_name(self.yol.name + ".tmp")
        gecici.write_text(d.metin(), encoding="utf-8")
        os.replace(gecici, self.yol)
        if sifirla:
            try:
                makine.son_zaman_yaz(d.son_zaman)
            except OSError as e:
                log.warning("clock value not stored: %s", type(e).__name__)
        else:
            self._saat(d.son_zaman)

    def durum(self, simdi=None):
        d = self.oku()
        s = lisans.durum_hesapla(d, self.makine(), time.time() if simdi is None else simdi,
                                 self.anahtarlar, derleme.derlenmis(), self.butunluk_tamam())
        if s.son_zaman > d.son_zaman:
            self._saat(s.son_zaman)
        return s

    def _saat(self, deger):
        try:
            if deger > makine.son_zaman_oku():
                makine.son_zaman_yaz(deger)
        except OSError as e:
            log.warning("clock value not stored: %s", type(e).__name__)
