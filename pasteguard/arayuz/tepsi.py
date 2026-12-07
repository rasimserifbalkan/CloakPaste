"""Tray icon and the clipboard flow: detect -> wait for an AI window -> alert -> mask."""

import logging
from collections import Counter

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .. import AD, SURUM, gunluk
from ..ceviri import D
from ..cekirdek import ayarlar as ayar_dosyasi
from ..cekirdek import olaylar
from ..cekirdek.ayarlar import temiz_sozluk
from ..cekirdek.desenler import TURLER, kurallari_kur
from ..cekirdek.hedef import hedef, tarayici_mi
from ..cekirdek.maskele import YER_TUTUCU, geri_coz, maskele
from ..lisans_istemcisi.lisans import Durum
from ..ozellikler import Ozellik, acik_mi
from ..sistem import paket
from ..sistem.pencere import gorev_cubugu_koyu_mu, on_plan, pano_gecmisi_acik
from .adres_sorgusu import AdresSorgusu
from . import tema
from .ayarlar_penceresi import LISANS_SAYFASI, AyarlarPenceresi
from .hakkinda import HakkindaPenceresi
from .pro_balonu import ProBalonu
from .isci import TespitIscisi
from .lisans_denetcisi import LisansDenetcisi
from .simgeler import kalkan_simgesi
from .tanitim import TanitimPenceresi
from .uyari import UyariKarti
from .yardim import YardimPenceresi, YeniliklerPenceresi

log = logging.getLogger(__name__)

_YOKLAMA_MS = 150  # foreground check while findings are pending; a tick is a cache hit


class Denetci(QObject):
    def __init__(self, veri_dizini):
        super().__init__()
        self._pano = QGuiApplication.clipboard()
        self._veri_dizini = veri_dizini
        self._ayar_yolu = veri_dizini / "ayarlar.json"
        self._olay_yolu = veri_dizini / "olaylar.jsonl"
        self._ayarlar, ayar_bozuk = ayar_dosyasi.yukle(self._ayar_yolu)
        # Free: every built-in type warns. Pro: masking, restoring, custom terms, event log.
        # _pro only shapes the UI; each Pro action verifies the license again when it runs.
        # The decision is made on the license worker (5.2): until it arrives Pro is off ("Checking
        # license") and free features run as usual.
        self._lisans = LisansDenetcisi(veri_dizini, self)
        self._pro = False
        self._lisans_son = (None, None)
        self._kurallar = self._kurallari_kur()
        self._pencere = None
        self._yardim = None
        self._eslesme = {}          # placeholder -> original; memory only
        self._bekleyen = None       # (text, findings) waiting for an AI window
        self._orijinal = None       # text before the last mask, for "undo"
        self._son_yazilan = None    # our own clipboard write, ignored on dataChanged
        self._duraklatildi = False
        self._her_yerde = self._ayarlar.her_yerde
        self._bekleyen_hedef = None # AI app the pending alert was shown for (event log)
        self._is_no = 0
        self._isciler = set()

        self._kart = UyariKarti()
        self._kart.maskele_istendi.connect(self._maskele)
        self._kart.yoksayildi.connect(self._yoksay)
        self._kart.geri_al_istendi.connect(self._geri_al)
        self._kart.pro_istendi.connect(lambda konum: self._pro_teklif(Ozellik.MASKELE.value, konum))
        self._lisans.degisti.connect(self._lisans_degisti)

        self._yoklama = QTimer(self, interval=_YOKLAMA_MS)
        self._yoklama.timeout.connect(self._hedefi_denetle)
        self._adres = AdresSorgusu(self)
        self._adres.geldi.connect(self._adres_geldi)
        QApplication.instance().aboutToQuit.connect(self._adres.kapat)

        self._simgeler = {
            "etkin": kalkan_simgesi("etkin", gorev_cubugu_koyu_mu()),
            "bulgu": kalkan_simgesi("uyari", gorev_cubugu_koyu_mu()),
            "duraklatildi": kalkan_simgesi("duraklatildi", gorev_cubugu_koyu_mu()),
        }
        self._tepsi = QSystemTrayIcon(self)
        self._tepsi.setContextMenu(self._menu_kur())
        self._tepsi.activated.connect(self._tepsi_tiklandi)
        self._durum_guncelle()
        self._tepsi.show()
        if ayar_bozuk:
            self._tepsi.showMessage(AD, D("hata.ayarlar_bozuk"), QSystemTrayIcon.MessageIcon.Warning)
        QTimer.singleShot(0, self._ilk_acilis)

        self._pano.dataChanged.connect(self._pano_degisti)

        # The MCP server (another process) may add terms or enable types: follow the file.
        # The directory is watched because an atomic replace drops a watch on the file itself.
        self._ayar_imzasi = self._imza()
        self._izleyici = QFileSystemWatcher([str(veri_dizini)], self)
        self._izleyici.directoryChanged.connect(self._ayar_dosyasi_degisti)

    # -- menu ------------------------------------------------------------------

    def _menu_kur(self):
        """proje-baslama-talimatlari.md 5.14.2: Open (bold, default) first; the product's own
        clipboard commands; the on/off toggles; Settings and Exit last. Status is in the tooltip."""
        menu = QMenu()
        ac = menu.addAction(D("menu.ac"), self.one_getir)
        yazi = ac.font()
        yazi.setBold(True)
        ac.setFont(yazi)
        menu.setDefaultAction(ac)
        menu.addSeparator()
        self._goster_eylem = menu.addAction(D("menu.uyariyi_goster"), self._uyariyi_ac)
        self._geri_coz_eylem = menu.addAction(D("menu.geri_coz"), self._geri_coz)
        self._unut_eylem = menu.addAction("", self._eslemeyi_unut)
        menu.addSeparator()
        self._duraklat_eylem = QAction(D("menu.duraklat"), menu, checkable=True)
        self._duraklat_eylem.toggled.connect(self._duraklat_degisti)
        menu.addAction(self._duraklat_eylem)
        self._bildirim_eylem = QAction(D("menu.bildirimler"), menu, checkable=True)
        self._bildirim_eylem.setChecked(self._ayarlar.bildirimler)
        self._bildirim_eylem.toggled.connect(self._bildirimler_degisti)
        menu.addAction(self._bildirim_eylem)
        self._her_yerde_eylem = QAction(D("menu.her_yerde"), menu, checkable=True)
        self._her_yerde_eylem.setChecked(self._her_yerde)
        self._her_yerde_eylem.toggled.connect(self._her_yerde_degisti)
        menu.addAction(self._her_yerde_eylem)
        menu.addSeparator()
        menu.addAction(D("menu.ayarlar"), lambda: self._ayarlari_ac(0))
        # 5.14.2 / 5.16.13: a fixed line, the user starts it (no icon, colour, counter or notification);
        # Free: "Get Pro" opens the Pro page; Pro: "License: Pro" opens the same page, now License.
        self._pro_eylem = menu.addAction("", lambda: self._ayarlari_ac(LISANS_SAYFASI))
        menu.addAction(D("menu.cikis"), lambda: self.cik("tepsi_menusu"))
        self._menu = menu
        return menu

    def _durum_guncelle(self):
        if self._duraklatildi:
            durum, sayi = "duraklatildi", 0
        elif self._bekleyen:
            durum, sayi = "bulgu", len(self._bekleyen[1])
        else:
            durum, sayi = "etkin", 0
        self._tepsi.setIcon(self._simgeler[durum])
        self._tepsi.setToolTip(D(f"tepsi.ipucu.{durum}", sayi=sayi))
        self._pro_eylem.setText(D("menu.lisans_pro") if self._pro else D("menu.pro_al"))
        self._goster_eylem.setVisible(bool(self._bekleyen))
        # Pro items stay visible in Free with a "Pro" mark (right-aligned, like a shortcut);
        # clicking one opens the License page: one explanation and the buy link (§A.1).
        acik = acik_mi(Ozellik.GERI_COZ, self._pro)
        rozet = "" if acik else "\t" + D("pro.rozet")
        self._geri_coz_eylem.setText(D("menu.geri_coz") + rozet)
        self._geri_coz_eylem.setEnabled(not acik or bool(self._eslesme))
        self._unut_eylem.setText(D("menu.eslemeyi_unut", sayi=len(self._eslesme)) + rozet)
        self._unut_eylem.setEnabled(not acik or bool(self._eslesme))

    # -- clipboard flow --------------------------------------------------------

    def _pano_metni(self):
        """None when the clipboard is empty, not text, or locked by another process."""
        veri = self._pano.mimeData()
        if veri is None or not veri.hasText():
            return None
        return veri.text()

    def _pano_degisti(self):
        if self._duraklatildi:
            return
        metin = self._pano_metni()
        if metin is not None and metin == self._son_yazilan:
            return
        self._is_no += 1
        if not metin:
            self._temizle()
            return
        isci = TespitIscisi(self._is_no, metin, self._kurallar)
        isci.bitti.connect(self._tespit_bitti)
        isci.hata.connect(self._tespit_hatasi)
        isci.finished.connect(lambda i=isci: self._isciler.discard(i))
        isci.finished.connect(isci.deleteLater)
        self._isciler.add(isci)
        isci.start()

    def _tespit_bitti(self, no, metin, bulgular):
        if no != self._is_no or self._duraklatildi:
            return  # a newer copy arrived meanwhile
        if not bulgular:
            self._temizle()
            return
        log.info("findings: %s", dict(Counter(b.tur for b in bulgular)))
        self._bekleyen = (metin, bulgular)
        self._durum_guncelle()
        if not self._hedefi_denetle():
            self._yoklama.start()

    def _tespit_hatasi(self, no):
        if no == self._is_no:
            self._tepsi.showMessage(AD, D("hata.tespit"), QSystemTrayIcon.MessageIcon.Warning)

    def _hedefi_denetle(self):
        """Alert when the foreground window is an AI chat (or always, if chosen)."""
        if not self._bekleyen:
            self._yoklama.stop()
            return False
        ai, bekleniyor = self._ai_hedefi(on_plan())
        if ai is None and (bekleniyor or not self._her_yerde):
            return False
        self._yoklama.stop()
        log.info("alert: target=%s", ai or "-")
        self._bekleyen_hedef = ai
        self._olay("uyari", ai, self._bekleyen[1])
        self._uyar(D(f"hedef.{ai}") if ai else None)
        return True

    def _ai_hedefi(self, p):
        """(AI id or None, waiting for the address bar?). For a browser the address bar
        decides; the title is only a fallback when the address cannot be read."""
        if tarayici_mi(p.yol) and p.hwnd:
            bilinen, okundu, ai = self._adres.bilinen(p.hwnd, p.baslik)
            if not bilinen:
                return None, True
            if okundu:
                return ai, False
        return hedef(p.yol, p.baslik), False

    def _adres_geldi(self):
        if self._bekleyen and self._yoklama.isActive():
            self._hedefi_denetle()

    def _uyar(self, hedef_adi):
        metin, bulgular = self._bekleyen
        onizleme, _ = maskele(metin, bulgular, self._eslesme)
        self._kart.uyar(hedef_adi, metin, bulgular, onizleme, pano_gecmisi_acik(),
                        pro=acik_mi(Ozellik.MASKELE, self._pro))

    def _temizle(self):
        self._bekleyen = None
        self._yoklama.stop()
        if self._kart.uyari_acik():
            self._kart.hide()
        self._durum_guncelle()

    def _yaz(self, metin):
        self._son_yazilan = metin
        # setText replaces every format; HTML/RTF copies would still hold the secret.
        self._pano.setText(metin)

    # -- user actions ----------------------------------------------------------

    def _izinli(self, ozellik, konum=None):
        """Asks the feature table with a license verified now. When the feature is closed, the
        Pro popover opens where the user clicked (5.16.2); nothing else happens."""
        if acik_mi(ozellik, self._lisans.pro_mu()):
            return True
        self._pro_teklif(ozellik.value, konum)
        return False

    def _pro_teklif(self, ozellik, konum=None):
        """Only ever called from a user's click or key press (5.16.1)."""
        self._balon = ProBalonu(ozellik)
        self._balon.nasil_istendi.connect(self.yardim_ac)
        self._balon.goster(konum)

    def _maskele(self):
        if not self._bekleyen:
            self._kart.hide()
            return
        if not self._izinli(Ozellik.MASKELE):
            return
        metin, bulgular = self._bekleyen
        if self._pano_metni() != metin:
            # The user copied something else after the alert; do not overwrite it.
            self._kart.bilgi(D("maskelendi.degisti.baslik"), D("maskelendi.degisti.alt"))
            return
        maskeli, self._eslesme = maskele(metin, bulgular, self._eslesme)
        self._orijinal = metin
        self._yaz(maskeli)
        self._bekleyen = None
        log.info("masked: %d values", len(bulgular))
        self._olay("maskele", self._bekleyen_hedef, bulgular)
        self._kart.maskelendi(len({metin[b.bas:b.son] for b in bulgular}))
        self._durum_guncelle()

    def _geri_al(self):
        if not self._izinli(Ozellik.GERI_AL):
            return
        if self._orijinal is not None and self._pano_metni() == self._son_yazilan:
            self._yaz(self._orijinal)
            self._olay("geri_al", self._bekleyen_hedef)
        self._orijinal = None
        self._kart.hide()

    def _yoksay(self):
        self._yoklama.stop()
        if self._bekleyen:
            self._olay("yoksay", self._bekleyen_hedef, self._bekleyen[1])

    def _uyariyi_ac(self):
        if self._bekleyen:
            ai, _ = self._ai_hedefi(on_plan())
            self._uyar(D(f"hedef.{ai}") if ai else None)

    def _geri_coz(self):
        if not self._izinli(Ozellik.GERI_COZ):
            return
        metin = self._pano_metni()
        if not metin:
            return
        sayi = sum(1 for m in YER_TUTUCU.finditer(metin) if m.group(0) in self._eslesme)
        if not sayi:
            self._bildir(D("geri_coz.yok"))
            return
        self._yaz(geri_coz(metin, self._eslesme))
        self._olay("geri_coz", self._ai_hedefi(on_plan())[0])
        self._bildir(D("geri_coz.tamam", sayi=sayi))

    def _bildir(self, metin):
        """Information balloon (5.14.5: useful, never an offer); off with "Show notifications"."""
        if self._ayarlar.bildirimler:
            self._tepsi.showMessage(AD, metin, self._simgeler["etkin"])

    def _eslemeyi_unut(self):
        if not self._izinli(Ozellik.GERI_COZ):
            return
        self._eslesme = {}
        self._orijinal = None
        self._durum_guncelle()

    def _her_yerde_degisti(self, acik):
        self._her_yerde = acik
        self._ayarlar.her_yerde = acik
        self._kaydet()
        self._esitle()
        if acik:
            self._hedefi_denetle()

    def _duraklat_degisti(self, acik):
        self._duraklatildi = acik
        if acik:
            self._temizle()
        else:
            self._pano_degisti()
        self._esitle()
        self._durum_guncelle()

    def _esitle(self):
        """Keep tray menu and settings window in step without echoing signals back."""
        for eylem, deger in ((self._her_yerde_eylem, self._her_yerde), (self._duraklat_eylem, self._duraklatildi),
                             (self._bildirim_eylem, self._ayarlar.bildirimler)):
            eylem.blockSignals(True)
            eylem.setChecked(deger)
            eylem.blockSignals(False)
        if self._pencere is not None:
            self._pencere.durum_ayarla(self._duraklatildi, self._her_yerde)

    # -- settings --------------------------------------------------------------

    def _ayarlari_ac(self, sayfa=None):
        if self._pencere is None:
            self._pencere = AyarlarPenceresi(self._ayarlar, self._olay_yolu, self._duraklatildi)
            self._pencere.her_yerde_degisti.connect(self._her_yerde_degisti)
            self._pencere.duraklat_degisti.connect(self._duraklat_degisti)
            self._pencere.kapali_turler_degisti.connect(self._kapali_turler_degisti)
            self._pencere.sozluk_degisti.connect(self._sozluk_degisti)
            self._pencere.anahtar_girildi.connect(self._lisans.anahtar_gir)
            self._pencere.lisans_yenile.connect(self._lisans.etkinlestir)
            self._pencere.lisans_tekrar.connect(self._lisans.tekrar_dene)
            self._pencere.lisans_kaldir.connect(self._lisans.kaldir)
            self._pencere.dil_degisti.connect(lambda v: self._tercih("dil", v))
            self._pencere.tema_degisti.connect(self._tema_degisti)
            self._pencere.bildirimler_degisti.connect(self._bildirimler_degisti)
            self._pencere.geri_coz_istendi.connect(self._geri_coz)
            self._pencere.yardim_istendi.connect(self.yardim_ac)
            self._pencere.hakkinda_istendi.connect(self._hakkinda)
            self._pencere.cikis_istendi.connect(lambda: self.cik("pencere_menusu"))
            self._pencere.konum_degisti.connect(lambda v: self._tercih("pencere", v))
            self._pencere.pro_teklif_istendi.connect(self._pro_teklif)
            self._pencere.lisans_goster(*self._lisans_son, self._lisans.kullanilan)
            self._pencere.konum_yukle(self._ayarlar.pencere)
        if sayfa is not None:
            self._pencere.sayfa_goster(sayfa)
        self._pencere.showNormal()
        self._pencere.raise_()
        self._pencere.activateWindow()

    def cik(self, sebep):
        gunluk.cikis(sebep)
        QApplication.quit()

    def one_getir(self):
        """Tray "Open", left click, and a second start of the program (5.3)."""
        self._ayarlari_ac()

    def anahtar_bagi(self, anahtar):
        """5.16.5 [M]: a verified key from the activation link opens the License page with the key
        filled in; activating stays the user's click. With a key already active only the page opens
        (the seat is freed with "Remove" first). The key is never logged."""
        log.info("etkinlestirme_bagi alindi")
        self._ayarlari_ac(LISANS_SAYFASI)
        sonuc = self._lisans_son[0]
        if sonuc is None or sonuc.durum not in (Durum.PRO, Durum.SURESI_DOLDU):
            self._pencere.anahtar_doldur(anahtar)

    def yardim_ac(self, konu="01-baslarken"):
        if self._yardim is None:
            self._yardim = YardimPenceresi()
        self._yardim.konu_ac(konu)
        self._yardim.showNormal()
        self._yardim.raise_()
        self._yardim.activateWindow()

    def _hakkinda(self):
        sonuc = self._lisans_son[0]
        durum = D("lisans.denetleniyor") if sonuc is None else D(f"lisans.durum.{sonuc.durum.value}")
        HakkindaPenceresi(durum, self._veri_dizini, self._pencere).exec()

    def _ilk_acilis(self):
        """First start: the intro once (skippable). After an update: "What's new" once.
        Non-modal: the tray keeps working while it is open. Marked as seen when shown, so a
        crash or logoff never brings it back again and again (5.14.6: no insisting)."""
        if not self._ayarlar.tanitim_goruldu:
            self._karsilama = TanitimPenceresi()
        elif self._ayarlar.son_surum and self._ayarlar.son_surum != SURUM:
            self._karsilama = YeniliklerPenceresi(SURUM)
        else:
            self._karsilama = None
        self._tercih("tanitim_goruldu", True)
        self._tercih("son_surum", SURUM)
        if self._karsilama is not None:
            self._karsilama.show()
        self._site_surumu_bildir()

    def _site_surumu_bildir(self):
        """Store build, once: the site download is installed too, so two copies run (two tray icons,
        two data folders). Only told; nothing of the other installation is removed or changed."""
        if self._ayarlar.site_surumu_bildirildi or not paket.paketli() or not paket.site_surumu_kurulu():
            return
        self._tercih("site_surumu_bildirildi", True)
        log.info("store build: site build also installed, told once")
        self._tepsi.showMessage(AD, D("store.site_surumu"), QSystemTrayIcon.MessageIcon.Information)

    def _tercih(self, alan, deger):
        """Settings only this window owns (language, window position, first-run flags)."""
        self._dis_degisikligi_al()
        if getattr(self._ayarlar, alan) != deger:
            setattr(self._ayarlar, alan, deger)
            self._kaydet()

    def _tema_degisti(self, deger):
        self._tercih("tema", deger)
        tema.tercih_uygula(QApplication.instance(), deger)

    def _bildirimler_degisti(self, acik):
        self._tercih("bildirimler", acik)
        self._esitle()
        if self._pencere is not None:
            self._pencere.ayarlari_goster(self._ayarlar)

    # The MCP server may have written the file since we last read it (the watcher's signal
    # can still be queued). Each save from the window therefore first takes that change in,
    # then applies only what the user changed on top of it.

    def _kapali_turler_degisti(self, turler):
        cevrilen = set(self._ayarlar.kapali_turler) ^ set(turler)  # the switch(es) the user flipped
        self._dis_degisikligi_al()
        kapali = set(self._ayarlar.kapali_turler)
        for t in cevrilen:
            (kapali.add if t in turler else kapali.discard)(t)
        self._ayarlar.kapali_turler = [t for t in TURLER if t in kapali]
        if self._pencere is not None:
            self._pencere.ayarlari_goster(self._ayarlar)
        self._kurallari_yenile()
        self._kaydet()

    def _sozluk_degisti(self, terimler):
        onceki = {t.casefold() for t in self._ayarlar.sozluk}
        self._dis_degisikligi_al()
        dis_eklenen = [t for t in self._ayarlar.sozluk if t.casefold() not in onceki]
        self._ayarlar.sozluk = temiz_sozluk(list(terimler) + dis_eklenen)
        self._kurallari_yenile()
        if not self._kaydet() and self._pencere is not None:
            self._pencere.sozluk_kaydedilemedi()

    def _dis_degisikligi_al(self):
        if self._imza() != self._ayar_imzasi:
            self._ayar_dosyasi_degisti()

    def _imza(self):
        try:
            st = self._ayar_yolu.stat()
        except FileNotFoundError:
            return None
        return st.st_mtime_ns, st.st_size

    def _ayar_dosyasi_degisti(self):
        """Logs and the event file live in the same folder, so first a cheap stat check."""
        imza = self._imza()
        if imza == self._ayar_imzasi:
            return
        self._ayar_imzasi = imza
        yeni, bozuk = ayar_dosyasi.yukle(self._ayar_yolu)
        if bozuk:
            self._tepsi.showMessage(AD, D("hata.ayarlar_bozuk"), QSystemTrayIcon.MessageIcon.Warning)
        if yeni == self._ayarlar:
            return
        log.info("settings changed outside the app, reloaded")
        self._ayarlar = yeni
        self._her_yerde = yeni.her_yerde
        self._esitle()
        if self._pencere is not None:
            self._pencere.ayarlari_goster(yeni)
        self._kurallari_yenile()

    def _kurallari_kur(self):
        sozluk = self._ayarlar.sozluk if acik_mi(Ozellik.SOZLUK, self._pro) else ()
        return kurallari_kur(self._ayarlar.kapali_turler, sozluk)

    def _lisans_degisti(self, sonuc, mesaj):
        self._lisans_son = (sonuc, mesaj)
        onceki, self._pro = self._pro, sonuc.durum.pro
        log.info("license: %s", sonuc.durum.value)
        if self._pencere is not None:
            self._pencere.lisans_goster(sonuc, mesaj, self._lisans.kullanilan)
        if onceki != self._pro:
            self._durum_guncelle()
            self._kurallari_yenile()

    def _kurallari_yenile(self):
        self._kurallar = self._kurallari_kur()
        self._pano_degisti()  # rescan the current clipboard with the new rules

    def _kaydet(self):
        try:
            ayar_dosyasi.kaydet(self._ayarlar, self._ayar_yolu)
            self._ayar_imzasi = self._imza()  # our own write is not an outside change
        except OSError as e:
            log.error("settings not saved: %s", e)
            self._tepsi.showMessage(AD, D("hata.ayarlar_kaydedilemedi"), QSystemTrayIcon.MessageIcon.Warning)
            return False
        return True

    def _olay(self, olay, ai=None, bulgular=()):
        """Event log (Pro) gets kind, app and per-type counts only."""
        if not acik_mi(Ozellik.OLAY_GECMISI, self._pro):
            return
        try:
            olaylar.yaz(self._olay_yolu, olay, ai, Counter(b.tur for b in bulgular))
        except OSError as e:
            log.error("event not written: %s", e)
            return
        if self._pencere is not None and self._pencere.isVisible():
            self._pencere.olaylari_yenile()

    def _tepsi_tiklandi(self, neden):
        """Left click (5.14.2): the pending alert if there is one, otherwise the main window."""
        if neden == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.one_getir()
        elif neden == QSystemTrayIcon.ActivationReason.Trigger:
            if self._bekleyen:
                self._uyariyi_ac()
            else:
                self.one_getir()
