"""Activation flow for the tray app (etkinlestirme-protokolu.md section 5).

Every license-file task (the decision, key entry, request and answer, remove, retry) runs on ONE worker
thread, one task at a time (proje-baslama-talimatlari.md 5.2: deciding verifies Ed25519 signatures, measured
30.9 ms median / 71.4 ms worst on an i5-5250U at 100 % load; network calls take up to 10 s). The UI thread only
keeps the last decision: until the first one arrives Pro is off and the status reads "Checking license"; free
features never wait for it. Free users never reach the network: nothing is sent until a key is entered.

The worker is a daemon Python thread with a queue, not a QThread: if the program closes during a request, a
running QThread being destroyed aborts the process, while a daemon thread simply ends with it.
"""

import logging
import queue
import sys
import threading
import time

from PySide6.QtCore import QObject, QTimer, Signal

from .. import gunluk
from ..lisans_istemcisi import etkinlestirme, lisans, urun_ayari
from ..lisans_istemcisi.lisans import Durum, LisansDosyasi
from ..sistem import derleme
from ..sistem.lisans_deposu import LisansDeposu

log = logging.getLogger(__name__)

_TEKRAR_MS = 15 * 60 * 1000       # activation pending: retry every 15 minutes
_YENILEME_MS = 6 * 60 * 60 * 1000  # renewal due / certificate expired: every 6 hours


class _Isci:
    """The license work itself, synchronous; LisansDenetcisi runs it on its worker thread. `yayin(sonuc,
    mesaj, kullanilan)` reports each decision. Never call it from the UI thread."""

    def __init__(self, depo, yayin=None):
        self.depo = depo
        self.karar = None        # last decision made here; None until the first
        self.kullanilan = None   # devices in use, as the server last said (memory only; 6.5)
        self._yayin = yayin or (lambda s, m, k: None)

    def _yayinla(self, anahtar=None, **alanlar):
        s = self.depo.durum()
        self.karar = s
        self._yayin(s, (anahtar, alanlar) if anahtar else None, self.kullanilan)
        return s

    def baslangic(self):
        s = self._yayinla()
        if s.durum is Durum.BEKLIYOR or s.yenile:
            self.etkinlestir()

    def anahtar_gir(self, ham):
        """Protocol row 87: with a valid certificate nothing is deleted before the request. Same key: only
        the request. Other key: the old key and certificate stay until the new request succeeds; if it
        fails the new key is not saved. No valid certificate: row 88 (save the key, then ask)."""
        anahtar = lisans.normalize(ham)
        if lisans.anahtar_coz(anahtar, self.depo.anahtarlar.urun) is None:
            self._yayinla("lisans.mesaj.gecersiz")
            return
        d = self.depo.oku()
        if anahtar == d.anahtar:
            self.etkinlestir()
            return
        if self._gecerli_belge(d):
            makine = self.depo.makine()
            c = etkinlestirme.etkinlestir(anahtar, makine) if makine else etkinlestirme.Cevap(ulasilamadi=True)
            if c.belge:
                self._belge_yaz(LisansDosyasi(anahtar=anahtar, son_zaman=d.son_zaman), c, ilk=True)
                return
            neden = "ulasilamadi" if c.ulasilamadi else "koltuk_dolu" if c.sebep == "koltuk_dolu" else "red"
            log.info("new key not activated, current license kept: %s (http %d)", neden, c.http_kodu)
            self._yayinla(f"lisans.mesaj.yeni_anahtar.{neden}", kullanilan=c.kullanilan, koltuk=c.koltuk)
            return
        self.depo.yaz(LisansDosyasi(anahtar=anahtar, son_zaman=d.son_zaman))
        self._yayinla()
        self.etkinlestir()

    def _gecerli_belge(self, d):
        """A certificate signed for this product, this key and this machine (its end date does not matter:
        it can be renewed). Before the first decision any certificate in the file counts (safe side)."""
        if not d.belge:
            return False
        if self.karar is None:
            return True
        bilgi = lisans.belge_coz(d.belge, self.depo.anahtarlar.etkinlestirme)
        return (bilgi is not None and bilgi["u"] == urun_ayari.SITE_KODU
                and bilgi["a"] == lisans.anahtar_ozeti(d.anahtar) and bilgi["m"] == self.depo.makine())

    def etkinlestir(self):
        d = self.depo.oku()
        makine = self.depo.makine()
        if not d.anahtar or not makine:
            return
        self._cevap(etkinlestirme.etkinlestir(d.anahtar, makine))

    def _belge_yaz(self, d, c, ilk=False):
        """A new certificate: saved with son_zaman = v (signed server time) in the file and the registry, even
        downwards (protocol 5: a clock that ran ahead once is forgiven)."""
        onceden_pro = self.depo.durum().durum.pro
        d.belge, d.red = c.belge, ""
        bilgi = lisans.belge_coz(c.belge, self.depo.anahtarlar.etkinlestirme)
        if bilgi is not None:
            d.son_zaman = bilgi["v"]
        self.kullanilan = c.kullanilan or None
        self.depo.yaz(d, sifirla=bilgi is not None)
        log.info("activation: certificate received (http %d)", c.http_kodu)
        s = self.depo.durum()
        if s.durum.pro and (ilk or not onceden_pro):
            # 5.16.5: once, at activation (not at each renewal); no lasting banner.
            s = self._yayinla("lisans.mesaj.etkinlesti", kullanilan=c.kullanilan or 1, koltuk=c.koltuk or s.koltuk)
        else:
            s = self._yayinla()
        if not s.durum.pro:
            # A signed reply that does not validate here (other machine, clock, keys).
            log.warning("activation: certificate rejected locally (%s)", s.durum.value)

    def _cevap(self, c):
        if c.ulasilamadi:
            log.info("activation: server unreachable (http %d)", c.http_kodu)   # 0 = no connection
            bekliyor = self.depo.durum().durum is Durum.BEKLIYOR
            self._yayinla("lisans.mesaj.ulasilamadi" if bekliyor else None)
            return
        if c.belge:
            self._belge_yaz(self.depo.oku(), c)
            return
        if c.sebep == "koltuk_dolu":
            log.info("activation: seats full (http %d)", c.http_kodu)
            # An existing certificate is kept.
            self._yayinla("lisans.mesaj.koltuk_dolu", kullanilan=c.kullanilan, koltuk=c.koltuk)
            return
        log.info("activation refused: %s (http %d)", c.sebep, c.http_kodu)
        d = self.depo.oku()
        d.belge, d.red = "", c.sebep
        self.depo.yaz(d)
        self._yayinla(f"lisans.red.{c.sebep}")

    def kaldir(self):
        """'Remove from this computer': the key and certificate are dropped here at once, then the seat is
        freed if the server is reachable."""
        d = self.depo.oku()
        makine = self.depo.makine()
        self.depo.yaz(LisansDosyasi(son_zaman=d.son_zaman))
        self.kullanilan = None
        self._yayinla("lisans.mesaj.kaldirildi")
        if d.anahtar and makine:
            tamam = etkinlestirme.birak(d.anahtar, makine)
            log.info("release: %s", "confirmed" if tamam else "not confirmed")

    def tekrar_dene(self):
        """After a refusal the user may ask again (e.g. support fixed the order)."""
        d = self.depo.oku()
        if d.red:
            d.red = ""
            self.depo.yaz(d)
        self.etkinlestir()


class LisansDenetcisi(QObject):
    degisti = Signal(object, object)          # (Sonuc, None or (translation key, fields)), on the UI thread
    _sonuc = Signal(object, object, object)   # emitted on the worker thread, delivered queued

    def __init__(self, veri_dizini, ebeveyn=None):
        super().__init__(ebeveyn)
        self.depo = LisansDeposu(veri_dizini / urun_ayari.LISANS_DOSYASI.name)
        self._son = None
        self.kullanilan = None
        self._giden = 0      # decisions sent by the worker
        self._gelen = 0      # ... and applied here
        self._isci = _Isci(self.depo, self._isciden)
        self._sonuc.connect(self._sonuc_geldi)
        self._kuyruk = queue.Queue()
        threading.Thread(target=self._calis, name="lisans", daemon=True).start()
        self._zamanlayici = QTimer(self, singleShot=True)
        self._zamanlayici.timeout.connect(self.etkinlestir)
        self._gonder(self._isci.baslangic)

    # -- worker ---------------------------------------------------------------------

    def _gonder(self, is_, *args):
        self._kuyruk.put((is_, args))

    def _calis(self):
        while True:
            is_, args = self._kuyruk.get()
            try:
                is_(*args)
            except Exception:   # a failed task must not stop the worker; logged as type + file:line only
                tur, _, yigin = sys.exc_info()
                log.error("license task failed: %s", gunluk.iz(tur, yigin))
            finally:
                self._kuyruk.task_done()

    def _isciden(self, sonuc, mesaj, kullanilan):
        self._giden += 1
        self._sonuc.emit(sonuc, mesaj, kullanilan)

    def _sonuc_geldi(self, s, mesaj, kullanilan):
        self._gelen += 1
        self._son = s
        self.kullanilan = kullanilan
        if s.durum is Durum.BEKLIYOR:
            self._zamanlayici.start(_TEKRAR_MS)
        elif s.durum is Durum.PRO and s.yenile or s.durum is Durum.SURESI_DOLDU:
            self._zamanlayici.start(_YENILEME_MS)
        else:
            self._zamanlayici.stop()
        self.degisti.emit(s, mesaj)

    def bosta(self):
        """Nothing queued or running, and every decision has reached the UI thread."""
        return self._kuyruk.unfinished_tasks == 0 and self._gelen == self._giden

    # -- state ------------------------------------------------------------------------

    def durum(self):
        """The last decision, or None while the first one is on its way."""
        return self._son

    def pro_mu(self):
        """The worker's last decision AND, on every call, the file itself checked again: the inline second
        proof on each Pro path, so one flipped flag does not open Pro. Read-only (writes stay with the
        worker); measured below 200 ms (tasks/todo.md, 1.0.4)."""
        if self._son is None or not self._son.durum.pro:
            return False
        return lisans.durum_hesapla(self.depo.oku(), self.depo.makine(), time.time(), self.depo.anahtarlar,
                                   derleme.derlenmis(), self.depo.butunluk_tamam()).durum.pro

    # -- user actions (queued; the result arrives through degisti) ------------------------

    def anahtar_gir(self, anahtar):
        self._gonder(self._isci.anahtar_gir, anahtar)

    def etkinlestir(self):
        self._gonder(self._isci.etkinlestir)

    def kaldir(self):
        self._gonder(self._isci.kaldir)

    def tekrar_dene(self):
        self._gonder(self._isci.tekrar_dene)
