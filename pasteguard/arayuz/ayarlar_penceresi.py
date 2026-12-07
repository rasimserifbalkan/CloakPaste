"""Main window (proje-baslama-talimatlari.md 5.15.3): menu bar, sidebar navigation and five pages
(General, Detection, Custom terms, Activity, License). Holds no state of its own: it shows what it
is given and reports changes by signal."""

from collections import Counter
from datetime import datetime, timedelta

from PySide6.QtCore import QByteArray, QDate, QPoint, QDateTime, QLocale, QRectF, Qt, QTime, QTimer, QUrl, Signal
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QFont, QFontDatabase, QGuiApplication,
                           QKeySequence, QPainter, QPalette, QShortcut, QTextCursor)
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QComboBox, QGridLayout, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QMenuBar, QPlainTextEdit, QScrollArea, QStackedWidget,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from .. import AD, baglantilar, satis
from ..ceviri import D
from ..cekirdek import olaylar
from ..cekirdek.ayarlar import temiz_sozluk
from ..cekirdek.desenler import TURLER
from ..lisans_istemcisi.lisans import Durum
from ..ozellikler import PRO_GEREKIR, Ozellik, acik_mi
from ..sistem import baslangic, paket
from .baslangic_satiri import baslangic_satiri
from ..sistem.pencere import pano_gecmisi_acik
from .gelkansoft_tema import etkin_belirtecler
from .bilesenler import (Anahtar, AyarSatiri, Dugme, GezinmeDugmesi, OzetKarti, Panel, Rozet,
                         ikincil, koyu_mu)
from .simgeler import renk, uygulama_simgesi

_KAYDETME_MS = 700
LISANS_SAYFASI = 4
# F1 opens the guide at the topic of the page on screen (5.14.6).
YARDIM_KONUSU = ("01-baslarken", "03-veri-turleri", "04-sozluk-ve-olaylar", "04-sozluk-ve-olaylar", "06-lisans")
_TABLO_SATIR = 200


def _baslik(metin, olcek=1.6):
    etiket = QLabel(metin)
    yazi = QFont(etiket.font())
    yazi.setPointSizeF(yazi.pointSizeF() * olcek)
    yazi.setWeight(QFont.Weight.DemiBold)
    etiket.setFont(yazi)
    return etiket


def _bolum(metin):
    etiket = QLabel(metin)
    yazi = QFont(etiket.font())
    yazi.setWeight(QFont.Weight.DemiBold)
    etiket.setFont(yazi)
    etiket.setContentsMargins(2, 10, 0, 0)
    return etiket


class _KenarCubugu(QWidget):
    """Sidebar surface, one step apart from the page background."""

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        pencere = self.palette().color(QPalette.ColorRole.Window)
        boyaci.fillRect(self.rect(), pencere.lighter(118) if koyu_mu(self.palette()) else pencere.darker(104))


class _Sayfa(QScrollArea):
    """Scrollable page with a title and an optional description."""

    def __init__(self, baslik, aciklama=""):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.viewport().setBackgroundRole(QPalette.ColorRole.Window)
        ic = QWidget()
        ic.setBackgroundRole(QPalette.ColorRole.Window)
        self.duzen = QVBoxLayout(ic)
        self.duzen.setContentsMargins(32, 28, 32, 28)
        self.duzen.setSpacing(10)
        self.baslik = _baslik(baslik)
        self.duzen.addWidget(self.baslik)
        self.aciklama = ikincil(QLabel(aciklama))
        self.aciklama.setWordWrap(True)
        self.aciklama.setVisible(bool(aciklama))
        self.duzen.addWidget(self.aciklama)
        self.duzen.addSpacing(6)
        self.setWidget(ic)

    def bitir(self):
        self.duzen.addStretch(1)


class _ProSeridi(QWidget):
    """'This is a Pro feature' strip on a Pro page (5.16.4: always visible, quiet). Its button is
    "Get Pro": the website in the browser, never a payment inside the app."""

    def __init__(self, lisansa_git):
        super().__init__()
        metin = QLabel(D("pro.serit"))
        metin.setWordWrap(True)
        git = Dugme(D("pro.serit.dugme"), birincil=True)
        git.clicked.connect(lisansa_git)
        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(16, 10, 12, 10)
        duzen.addWidget(metin, 1)
        duzen.addWidget(git)

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        zemin = QColor(etkin_belirtecler().vurgu_acik)
        boyaci.setPen(Qt.PenStyle.NoPen)
        boyaci.setBrush(zemin)
        boyaci.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)


class AyarlarPenceresi(QWidget):
    her_yerde_degisti = Signal(bool)
    duraklat_degisti = Signal(bool)
    kapali_turler_degisti = Signal(list)
    sozluk_degisti = Signal(list)
    anahtar_girildi = Signal(str)
    lisans_yenile = Signal()
    lisans_tekrar = Signal()
    lisans_kaldir = Signal()
    dil_degisti = Signal(str)
    tema_degisti = Signal(str)
    bildirimler_degisti = Signal(bool)
    geri_coz_istendi = Signal()
    yardim_istendi = Signal(str)
    hakkinda_istendi = Signal()
    cikis_istendi = Signal()
    konum_degisti = Signal(str)
    pro_teklif_istendi = Signal(str, QPoint)   # feature, where to show the popover

    def __init__(self, ayarlar, olay_yolu, duraklatildi):
        super().__init__()
        self._olay_yolu = olay_yolu
        self.setWindowTitle(AD)
        self.setWindowIcon(uygulama_simgesi())
        self.setMinimumSize(760, 540)

        self._yigin = QStackedWidget()
        self._yigin.addWidget(self._genel_sayfasi(ayarlar, duraklatildi))
        self._yigin.addWidget(self._algilama_sayfasi(ayarlar))
        self._yigin.addWidget(self._sozluk_sayfasi(ayarlar))
        self._yigin.addWidget(self._olaylar_sayfasi())
        self._yigin.addWidget(self._lisans_sayfasi())

        yan = _KenarCubugu()
        yan.setFixedWidth(210)
        yan_duzen = QVBoxLayout(yan)
        yan_duzen.setContentsMargins(12, 20, 12, 16)
        yan_duzen.setSpacing(2)
        marka = QHBoxLayout()
        marka.setContentsMargins(8, 0, 0, 14)
        marka.setSpacing(10)
        self._marka_simge = QLabel()
        marka.addWidget(self._marka_simge)
        marka.addWidget(_baslik(AD, 1.15), 1)
        yan_duzen.addLayout(marka)
        grup = QButtonGroup(self)
        for i, anahtar in enumerate(("ayarlar.genel", "ayarlar.algilama", "ayarlar.sozluk", "ayarlar.olaylar",
                                     "ayarlar.lisans")):
            d = GezinmeDugmesi(D(anahtar), D("pro.rozet"))
            grup.addButton(d, i)
            yan_duzen.addWidget(d)
        grup.idClicked.connect(self._sayfa_degisti)
        grup.button(0).setChecked(True)
        self._gezinme = grup
        yan_duzen.addStretch(1)
        self._durum = ikincil(QLabel())
        self._durum.setContentsMargins(8, 0, 0, 0)
        yan_duzen.addWidget(self._durum)
        # Edition (5.14.3 status bar, 5.16.4): "Free edition" is a link that opens the Pro popover
        # when clicked; nothing opens on its own.
        self._surum = QLabel()
        self._surum.setContentsMargins(8, 2, 0, 0)
        self._surum.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self._surum.linkActivated.connect(
            lambda _: self.pro_teklif_istendi.emit("genel", self._surum.mapToGlobal(self._surum.rect().topLeft())))
        yan_duzen.addWidget(self._surum)

        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.setSpacing(0)
        duzen.setMenuBar(self._menu_cubugu())
        duzen.addWidget(yan)
        duzen.addWidget(self._yigin, 1)
        for i in range(self._yigin.count()):      # Ctrl+1 ... Ctrl+5: pages
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda i=i: self.sayfa_goster(i))
        self.durum_ayarla(duraklatildi, ayarlar.her_yerde)

    def _menu_cubugu(self):
        """5.14.1: every command is also in the menu; access keys come from the language files."""
        cubuk = QMenuBar(self)
        dosya = cubuk.addMenu(D("menubar.dosya"))
        cikis = dosya.addAction(D("menubar.cikis"), self.cikis_istendi)
        cikis.setShortcut(QKeySequence("Ctrl+Q"))

        araclar = cubuk.addMenu(D("menubar.araclar"))
        self._geri_coz_eylem = araclar.addAction(D("menubar.geri_coz"), self.geri_coz_istendi)
        self._duraklat_eylem = QAction(D("menubar.duraklat"), self, checkable=True)
        self._duraklat_eylem.toggled.connect(self.duraklat_degisti)
        araclar.addAction(self._duraklat_eylem)
        araclar.addSeparator()
        araclar.addAction(D("menubar.ayarlar"), lambda: self.sayfa_goster(0))

        yardim = cubuk.addMenu(D("menubar.yardim"))
        kilavuz = yardim.addAction(D("menubar.kilavuz"), self._yardim)
        kilavuz.setShortcut(QKeySequence(QKeySequence.StandardKey.HelpContents))
        yardim.addAction(D("menubar.sss"), lambda: QDesktopServices.openUrl(QUrl(baglantilar.adres("sss"))))
        yardim.addSeparator()
        yardim.addAction(D("menubar.lisans"), lambda: self.sayfa_goster(LISANS_SAYFASI))
        self._pro_al_eylem = yardim.addAction(D("menubar.pro_al"), lambda: self.sayfa_goster(LISANS_SAYFASI))
        yardim.addSeparator()
        yardim.addAction(D("menubar.log"), self._log_klasorunu_ac)
        yardim.addAction(D("menubar.destek"), lambda: QDesktopServices.openUrl(QUrl(baglantilar.destek_postasi())))
        yardim.addSeparator()
        yardim.addAction(D("menubar.hakkinda"), self.hakkinda_istendi)
        return cubuk

    def _pro_al(self):
        QDesktopServices.openUrl(QUrl(baglantilar.adres("satin_al")))

    def _yardim(self):
        self.yardim_istendi.emit(YARDIM_KONUSU[self._yigin.currentIndex()])

    def _log_klasorunu_ac(self):
        # Store build: Explorer runs outside the package and needs the folder's real place
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(paket.disaridan_yol(self._olay_yolu.parent))))

    # -- pages ---------------------------------------------------------------

    def _genel_sayfasi(self, ayarlar, duraklatildi):
        s = _Sayfa(D("ayarlar.genel"))
        panel = Panel()
        self._her_yerde = Anahtar()
        self._her_yerde.setChecked(ayarlar.her_yerde)
        self._her_yerde.toggled.connect(self.her_yerde_degisti)
        panel.ekle(AyarSatiri(D("ayarlar.her_yerde"), D("ayarlar.her_yerde.aciklama"), self._her_yerde))
        satir, self._baslangic = baslangic_satiri()   # switch None in the Store build
        panel.ekle(satir)
        self._duraklat = Anahtar()
        self._duraklat.setChecked(duraklatildi)
        self._duraklat.toggled.connect(self.duraklat_degisti)
        panel.ekle(AyarSatiri(D("ayarlar.duraklat"), D("ayarlar.duraklat.aciklama"), self._duraklat))
        s.duzen.addWidget(panel)

        s.duzen.addWidget(_bolum(D("ayarlar.gecmis.bolum")))
        gecmis = Panel()
        ac = Dugme(D("ayarlar.gecmis.ac"))
        ac.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("ms-settings:clipboard")))
        self._gecmis_satiri = gecmis.ekle(AyarSatiri("", "", ac))
        s.duzen.addWidget(gecmis)

        s.duzen.addWidget(_bolum(D("ayarlar.gorunum.bolum")))
        gorunum = Panel()
        self._dil = self._secim([("sistem", D("ayarlar.dil.sistem"))] + [(k, D(f"dil.{k}")) for k in ("tr", "en")],
                                ayarlar.dil, self.dil_degisti)
        gorunum.ekle(AyarSatiri(D("ayarlar.dil"), D("ayarlar.dil.aciklama"), self._dil))
        self._tema = self._secim([(k, D(f"ayarlar.tema.{k}")) for k in ("sistem", "acik", "koyu")],
                                 ayarlar.tema, self.tema_degisti)
        gorunum.ekle(AyarSatiri(D("ayarlar.tema"), D("ayarlar.tema.aciklama"), self._tema))
        self._bildirimler = Anahtar()
        self._bildirimler.setChecked(ayarlar.bildirimler)
        self._bildirimler.toggled.connect(self.bildirimler_degisti)
        gorunum.ekle(AyarSatiri(D("ayarlar.bildirimler"), D("ayarlar.bildirimler.aciklama"), self._bildirimler))
        s.duzen.addWidget(gorunum)

        s.duzen.addWidget(_bolum(D("ayarlar.destek.bolum")))
        destek = Panel()
        log = Dugme(D("ayarlar.log.ac"))
        log.clicked.connect(self._log_klasorunu_ac)
        destek.ekle(AyarSatiri(D("ayarlar.log"), D("ayarlar.log.aciklama"), log))
        s.duzen.addWidget(destek)
        s.bitir()
        return s

    def _secim(self, secenekler, secili, sinyal):
        kutu = QComboBox()
        for kod, metin in secenekler:
            kutu.addItem(metin, kod)
        kutu.setCurrentIndex(max(0, kutu.findData(secili)))
        kutu.currentIndexChanged.connect(lambda i: sinyal.emit(kutu.itemData(i)))
        return kutu

    def _algilama_sayfasi(self, ayarlar):
        s = _Sayfa(D("ayarlar.algilama"), D("ayarlar.algilama.aciklama"))
        panel = Panel()
        self._tur_anahtarlari = {}
        for tur in TURLER:
            a = Anahtar()
            a.setChecked(tur not in ayarlar.kapali_turler)
            a.toggled.connect(self._turler_degisti)
            satir = AyarSatiri(D(f"tur.{tur}"), D(f"ornek.{tur}"), a)
            satir.aciklama.setFont(self._es_aralikli(satir.aciklama.font()))
            panel.ekle(satir)
            self._tur_anahtarlari[tur] = a
        s.duzen.addWidget(panel)
        s.bitir()
        return s

    def _sozluk_sayfasi(self, ayarlar):
        s = _Sayfa(D("ayarlar.sozluk"), D("ayarlar.sozluk.aciklama"))
        self._sozluk_seridi = _ProSeridi(self._pro_al)
        s.duzen.addWidget(self._sozluk_seridi)
        self._sozluk = QPlainTextEdit()
        self._sozluk.setPlaceholderText(D("ayarlar.sozluk.ornek"))
        self._sozluk.setPlainText("\n".join(ayarlar.sozluk))
        self._bilinen_sozluk = list(ayarlar.sozluk)  # last list saved to / read from the file
        self._sozluk.setMinimumHeight(260)
        s.duzen.addWidget(self._sozluk, 1)
        alt = QHBoxLayout()
        self._sozluk_sayi = ikincil(QLabel())
        self._sozluk_durum = ikincil(QLabel())
        alt.addWidget(self._sozluk_sayi, 1)
        alt.addWidget(self._sozluk_durum)
        s.duzen.addLayout(alt)
        self._kaydet = QTimer(self, singleShot=True, interval=_KAYDETME_MS)
        self._kaydet.timeout.connect(self._sozlugu_kaydet)
        self._sozluk.textChanged.connect(self._sozluk_yazildi)
        self._sozluk_sayisini_goster()
        return s

    def _olaylar_sayfasi(self):
        s = _Sayfa(D("ayarlar.olaylar"), D("ayarlar.olaylar.aciklama"))
        self._olay_seridi = _ProSeridi(self._pro_al)
        s.duzen.addWidget(self._olay_seridi)
        kartlar = QHBoxLayout()
        kartlar.setSpacing(10)
        self._kart_uyari = OzetKarti(D("olaylar.kart.uyari"), renk("uyari"))
        self._kart_maskele = OzetKarti(D("olaylar.kart.maskele"), renk("etkin"))
        self._kart_yoksay = OzetKarti(D("olaylar.kart.yoksay"), renk("duraklatildi"))
        for k in (self._kart_uyari, self._kart_maskele, self._kart_yoksay):
            kartlar.addWidget(k, 1)
        s.duzen.addLayout(kartlar)
        s.duzen.addWidget(_bolum(D("olaylar.sik_turler")))
        self._rozetler = QHBoxLayout()
        self._rozetler.setSpacing(6)
        s.duzen.addLayout(self._rozetler)
        s.duzen.addWidget(_bolum(D("olaylar.son")))
        self._tablo = QTreeWidget()
        self._tablo.setRootIsDecorated(False)
        self._tablo.setUniformRowHeights(True)
        self._tablo.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._tablo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._tablo.setHeaderLabels([D("olaylar.sutun.zaman"), D("olaylar.sutun.olay"),
                                     D("olaylar.sutun.uygulama"), D("olaylar.sutun.turler")])
        baslik = self._tablo.header()
        baslik.setStretchLastSection(True)
        baslik.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        fm = self._tablo.fontMetrics()
        # Widths from the widest real content in this locale and language: the date is formatted
        # by the region setting (e.g. "12/28/2026 11:59 PM" is longer than "28.12.2026 23:59").
        en_uzun_tarih = QLocale().toString(QDateTime(QDate(2026, 12, 28), QTime(23, 59)), QLocale.FormatType.ShortFormat)
        en_uzun_olay = max((D(f"olay.{o}") for o in olaylar.OLAYLAR), key=fm.horizontalAdvance)
        en_uzun_hedef = max((D(f"hedef.{h}") for h in ("claude", "chatgpt", "gemini", "copilot", "mcp")),
                            key=fm.horizontalAdvance)
        for i, ornek in enumerate((en_uzun_tarih, en_uzun_olay, en_uzun_hedef)):
            self._tablo.setColumnWidth(i, fm.horizontalAdvance(ornek) + 28)
        self._tablo.setMinimumHeight(240)
        s.duzen.addWidget(self._tablo, 1)
        self._bos = ikincil(QLabel(D("olaylar.bos")))
        self._bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s.duzen.addWidget(self._bos)
        return s

    def _pro_teklifi(self):
        """5.16.4a: what Pro adds, generated from ozellikler.py (never typed by hand), the price line
        of 5.16.3, [Get Pro] (website in the browser, no payment here) and "I already have a key".
        Shown only while Pro is not active; nothing here opens by itself."""
        teklif = QWidget()
        t = QVBoxLayout(teklif)
        t.setContentsMargins(0, 0, 0, 0)
        t.setSpacing(8)
        deger = QLabel(D("pro.sayfa.deger"))
        deger.setWordWrap(True)
        t.addWidget(deger)

        tablo = Panel()
        ic = QWidget()
        izgara = QGridLayout(ic)
        izgara.setContentsMargins(16, 12, 16, 12)
        izgara.setHorizontalSpacing(24)
        izgara.setVerticalSpacing(8)
        for sutun, anahtar in enumerate(("pro.tablo.ozellik", "pro.tablo.ucretsiz", "pro.tablo.pro")):
            izgara.addWidget(_bolum(D(anahtar)), 0, sutun, Qt.AlignmentFlag.AlignLeft if sutun == 0
                             else Qt.AlignmentFlag.AlignCenter)
        for satir, ozellik in enumerate(Ozellik, start=1):
            ad = QLabel(D(f"ozellik.{ozellik.value}"))
            ad.setWordWrap(True)
            hucre = QVBoxLayout()
            hucre.setSpacing(2)
            hucre.addWidget(ad)
            if PRO_GEREKIR[ozellik]:
                fayda = ikincil(QLabel(D(f"pro.balon.{ozellik.value}.fayda")))
                fayda.setWordWrap(True)
                hucre.addWidget(fayda)
            izgara.addLayout(hucre, satir, 0)
            for sutun, var in ((1, not PRO_GEREKIR[ozellik]), (2, True)):
                isaret = QLabel("✓" if var else "—")
                isaret.setAccessibleName(D("pro.tablo.var" if var else "pro.tablo.yok"))
                izgara.addWidget(isaret, satir, sutun, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignTop)
        izgara.setColumnStretch(0, 1)
        tablo.ekle(ic)
        t.addWidget(tablo)

        self._fiyat = QLabel()
        self._fiyat.setWordWrap(True)
        yazi = QFont(self._fiyat.font())
        yazi.setWeight(QFont.Weight.DemiBold)
        self._fiyat.setFont(yazi)
        t.addWidget(self._fiyat)
        self._ekip = ikincil(QLabel())
        self._ekip.setWordWrap(True)
        t.addWidget(self._ekip)

        dugmeler = QHBoxLayout()
        dugmeler.setSpacing(16)
        self._satin_al = Dugme(D("pro.al"), birincil=True)
        self._satin_al.clicked.connect(self._pro_al)
        dugmeler.addWidget(self._satin_al)
        var = QLabel(f'<a href="#">{D("pro.anahtarim_var")}</a>')
        var.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        var.linkActivated.connect(lambda _: self._anahtar_ac())
        dugmeler.addWidget(var)
        dugmeler.addStretch(1)
        t.addLayout(dugmeler)
        t.addWidget(ikincil(QLabel(D("pro.iade"))))
        return teklif

    def _fiyat_goster(self):
        yerel = QLocale()
        fiyat, ekip, bitis = satis.gecerli()
        ortak = {"para": satis.PARA, "bilgisayar": satis.BILGISAYAR}
        if bitis is None:
            self._fiyat.setText(D("pro.fiyat", fiyat=yerel.toString(fiyat, "f", 2), **ortak))
        else:
            self._fiyat.setText(D("pro.lansman", fiyat=yerel.toString(fiyat, "f", 2),
                                  normal=yerel.toString(satis.FIYAT, "f", 2),
                                  tarih=yerel.toString(bitis, QLocale.FormatType.ShortFormat), **ortak))
        self._ekip.setText(D("pro.ekip", fiyat=yerel.toString(ekip, "f", 2), para=satis.PARA,
                             bilgisayar=satis.EKIP_BILGISAYAR))
        self._ekip.setVisible(satis.EKIP_SATISTA)   # nothing is shown that cannot be bought (B.1 rule 5)

    def _anahtar_ac(self):
        self._anahtar_istendi = True
        self._anahtar_alani.show()
        self._anahtar.setFocus()

    def anahtar_doldur(self, anahtar):
        """5.16.5 one-click activation: the key from the e-mail link is put in the field; the user
        presses Activate (never started from here: another site can trigger the link too)."""
        self._anahtar_ac()
        self._anahtar.setText(anahtar)
        # The field sits below the Pro table: scroll it into view once the layout has settled
        # (the installed 1.0.1 opened the page with the filled field out of sight).
        QTimer.singleShot(0, lambda: self._lisans_sayfa.ensureWidgetVisible(self._anahtar_alani, 0, 16))

    def _lisans_sayfasi(self):
        s = _Sayfa(D("pro.sayfa.baslik"), "")
        self._lisans_sayfa = s
        self._anahtar_istendi = False
        durum = Panel()
        ic = QWidget()
        ic_duzen = QVBoxLayout(ic)
        ic_duzen.setContentsMargins(16, 14, 16, 14)
        ic_duzen.setSpacing(4)
        self._lisans_durum = _baslik("", 1.2)
        self._lisans_detay = ikincil(QLabel())
        self._lisans_mesaj = QLabel()
        self._lisans_mesaj.setWordWrap(True)
        for w in (self._lisans_durum, self._lisans_detay, self._lisans_mesaj):
            ic_duzen.addWidget(w)
        durum.ekle(ic)
        s.duzen.addWidget(durum)

        self._teklif = self._pro_teklifi()
        s.duzen.addWidget(self._teklif)
        self._fiyat_goster()

        # Key entry: hidden while a key is active (Pro / expired), so the page has no idle primary
        # button (5.15.3); "Remove from this computer" frees the seat before entering another key.
        self._anahtar_alani = QWidget()
        alan = QVBoxLayout(self._anahtar_alani)
        alan.setContentsMargins(0, 0, 0, 0)
        alan.addWidget(_bolum(D("lisans.anahtar.bolum")))
        self._anahtar = QLineEdit()
        self._anahtar.setPlaceholderText(D("lisans.anahtar.ornek"))
        self._anahtar.setAccessibleName(D("lisans.anahtar.bolum"))
        self._anahtar.setFont(self._es_aralikli(self._anahtar.font()))
        etkinlestir = Dugme(D("lisans.etkinlestir"))   # the page's one primary button is Get Pro
        etkinlestir.clicked.connect(self._anahtar_gonder)
        self._anahtar.returnPressed.connect(self._anahtar_gonder)
        satir = QHBoxLayout()
        satir.addWidget(self._anahtar, 1)
        satir.addWidget(etkinlestir)
        alan.addLayout(satir)
        s.duzen.addWidget(self._anahtar_alani)

        eylemler = QHBoxLayout()
        self._yenile_d = Dugme(D("lisans.yenile"))
        self._yenile_d.clicked.connect(self.lisans_yenile)
        self._tekrar_d = Dugme(D("lisans.tekrar"))
        self._tekrar_d.clicked.connect(self.lisans_tekrar)
        self._kaldir_d = Dugme(D("lisans.kaldir"))
        self._kaldir_d.clicked.connect(self.lisans_kaldir)
        for d in (self._yenile_d, self._tekrar_d, self._kaldir_d):
            eylemler.addWidget(d)
        eylemler.addStretch(1)
        s.duzen.addLayout(eylemler)
        kayip = QLabel(f'<a href="{baglantilar.adres("kayip_anahtar")}">{D("lisans.kaybettim")}</a>')
        kayip.setOpenExternalLinks(True)
        kayip.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        s.duzen.addWidget(kayip)

        s.duzen.addWidget(_bolum(D("lisans.gizlilik_bolum")))
        s.duzen.addWidget(ikincil(QLabel(D("lisans.gizlilik"))))
        s.bitir()
        return s

    # -- updates -------------------------------------------------------------

    def lisans_goster(self, sonuc, mesaj, kullanilan=None):
        """sonuc: lisans.Sonuc; mesaj: None or (translation key, fields); kullanilan: devices in
        use as last reported by the server (None until an activation/renewal this session).
        sonuc None: the first decision is still on the license worker (5.2); Pro stays off meanwhile."""
        if sonuc is None:
            self._lisans_durum.setText(D("lisans.denetleniyor"))
            self._lisans_detay.setText("")
            self._lisans_mesaj.setVisible(False)
            for dugme in (self._kaldir_d, self._yenile_d, self._tekrar_d):
                dugme.setVisible(False)
            self.pro_ayarla(False)
            self._surum.setText(D("lisans.denetleniyor"))   # the status line, no link and no window
            return
        d = sonuc.durum
        self._lisans_durum.setText(D(f"lisans.durum.{d.value}"))
        if d is Durum.PRO or d is Durum.SURESI_DOLDU:
            tarih = QLocale().toString(QDateTime.fromSecsSinceEpoch(sonuc.bitis).date(), QLocale.FormatType.ShortFormat)
            cihaz = (D("lisans.cihaz.bilinen", kullanilan=kullanilan, koltuk=sonuc.koltuk) if kullanilan
                     else D("lisans.cihaz.toplam", koltuk=sonuc.koltuk))
            self._lisans_detay.setText(D(f"lisans.detay.{d.value}", tarih=tarih, cihaz=cihaz))
        else:
            self._lisans_detay.setText(D(f"lisans.detay.{d.value}"))
        self._lisans_mesaj.setText(D(mesaj[0], **mesaj[1]) if mesaj else "")
        self._lisans_mesaj.setVisible(bool(mesaj))
        anahtar_var = d not in (Durum.UCRETSIZ, Durum.GELISTIRICI)
        self._kaldir_d.setVisible(anahtar_var)
        self._yenile_d.setVisible(d in (Durum.BEKLIYOR, Durum.PRO, Durum.SURESI_DOLDU))
        self._tekrar_d.setVisible(d is Durum.REDDEDILDI)
        # Free and never asked: the key field waits behind "I already have a key"; once a key exists
        # (pending, refused, not correct) it stays visible so another key can be entered.
        self._anahtar_alani.setVisible(d not in (Durum.PRO, Durum.SURESI_DOLDU)
                                       and (self._anahtar_istendi or d is not Durum.UCRETSIZ or bool(mesaj)))
        if d.pro:
            self._anahtar.clear()
        self.pro_ayarla(d.pro)

    def pro_ayarla(self, pro):
        sozluk = acik_mi(Ozellik.SOZLUK, pro)
        olaylar_ = acik_mi(Ozellik.OLAY_GECMISI, pro)
        self._sozluk_seridi.setVisible(not sozluk)
        self._sozluk.setReadOnly(not sozluk)     # the list is kept, only not editable
        self._olay_seridi.setVisible(not olaylar_)
        self._gezinme.button(2).pro_rozeti(not sozluk)
        self._gezinme.button(3).pro_rozeti(not olaylar_)
        geri_coz = acik_mi(Ozellik.GERI_COZ, pro)
        self._geri_coz_eylem.setText(D("menubar.geri_coz") + ("" if geri_coz else "\t" + D("pro.rozet")))
        self._pro_al_eylem.setVisible(not pro)
        self._teklif.setVisible(not pro)
        # 5.16.4a: one plain "Pro" item in the navigation; once Pro is active it is the License page
        self._gezinme.button(LISANS_SAYFASI).setText(D("ayarlar.lisans") if pro else D("ayarlar.pro"))
        self._lisans_sayfa.baslik.setText(D("ayarlar.lisans") if pro else D("pro.sayfa.baslik"))
        self._surum.setText(D("ayarlar.surum.pro") if pro else f'<a href="#">{D("ayarlar.surum.ucretsiz")}</a>')
        for i, kilitli in ((2, not sozluk), (3, not olaylar_)):   # 5.16.9: the name says it is locked
            d = self._gezinme.button(i)
            d.setAccessibleName(d.text() + (" (Pro, " + D("pro.kilitli") + ")" if kilitli else ""))

    def _anahtar_gonder(self):
        if self._anahtar.text().strip():
            self.anahtar_girildi.emit(self._anahtar.text())


    def durum_ayarla(self, duraklatildi, her_yerde):
        for anahtar, deger in ((self._duraklat, duraklatildi), (self._her_yerde, her_yerde),
                               (self._duraklat_eylem, duraklatildi)):
            anahtar.blockSignals(True)
            anahtar.setChecked(deger)
            anahtar.blockSignals(False)
        self._marka_simge.setPixmap(uygulama_simgesi().pixmap(28, 28))
        self._durum.setText(D("menu.durum.duraklatildi" if duraklatildi else "ayarlar.durum.etkin"))

    def olaylari_yenile(self):
        kayitlar = olaylar.oku(self._olay_yolu)
        sayac, turler = olaylar.ozet(kayitlar, datetime.now() - timedelta(days=7))
        self._kart_uyari.sayi.setText(QLocale().toString(sayac["uyari"]))
        self._kart_maskele.sayi.setText(QLocale().toString(sayac["maskele"]))
        self._kart_yoksay.sayi.setText(QLocale().toString(sayac["yoksay"]))
        while (oge := self._rozetler.takeAt(0)) is not None:
            if oge.widget():
                oge.widget().deleteLater()
        for tur, n in Counter(turler).most_common(6):
            self._rozetler.addWidget(Rozet(D(f"tur.{tur}"), n))
        if not turler:
            self._rozetler.addWidget(ikincil(QLabel(D("olaylar.tur_yok"))))
        self._rozetler.addStretch(1)

        self._tablo.clear()
        yerel = QLocale()
        for k in kayitlar[:_TABLO_SATIR]:
            turler_metni = ", ".join(D("olaylar.tur_sayi", tur=D(f"tur.{t}"), sayi=n) for t, n in k["turler"].items())
            QTreeWidgetItem(self._tablo, [
                yerel.toString(QDateTime(k["zaman"]), QLocale.FormatType.ShortFormat),
                D(f"olay.{k['olay']}"),
                D(f"hedef.{k['hedef']}") if k["hedef"] else "—",
                turler_metni,
            ])
        self._tablo.setVisible(bool(kayitlar))
        self._bos.setVisible(not kayitlar)

    def _gecmisi_yenile(self):
        acik = pano_gecmisi_acik()
        self._gecmis_satiri.baslik.setText(D("ayarlar.gecmis.acik" if acik else "ayarlar.gecmis.kapali"))
        self._gecmis_satiri.aciklama.setText(D("ayarlar.gecmis.acik.aciklama" if acik else "ayarlar.gecmis.kapali.aciklama"))
        self._gecmis_satiri.aciklama.show()

    # -- slots ---------------------------------------------------------------

    def sayfa_goster(self, i):
        self._gezinme.button(i).setChecked(True)
        self._sayfa_degisti(i)

    def _sayfa_degisti(self, i):
        self._yigin.setCurrentIndex(i)
        if i == 3:
            self.olaylari_yenile()

    def _turler_degisti(self):
        self.kapali_turler_degisti.emit([t for t, a in self._tur_anahtarlari.items() if not a.isChecked()])

    def _sozluk_yazildi(self):
        self._sozluk_durum.setText("")
        self._sozluk_sayisini_goster()
        self._kaydet.start()

    def _sozluk_sayisini_goster(self):
        sayi = len(temiz_sozluk(self._sozluk.toPlainText().splitlines()))
        self._sozluk_sayi.setText(D("ayarlar.sozluk.sayi", sayi=QLocale().toString(sayi)))

    def _sozlugu_kaydet(self):
        terimler = temiz_sozluk(self._sozluk.toPlainText().splitlines())
        self._bilinen_sozluk = terimler
        self.sozluk_degisti.emit(terimler)
        self._sozluk_durum.setText(D("ayarlar.sozluk.kaydedildi"))

    def ayarlari_goster(self, ayarlar):
        """Settings changed outside this window (MCP server). Toggles are set with signals
        blocked so the update is not saved back. While the user is typing (save pending),
        the text is not replaced: terms new in the file are appended at the end, so the pending
        save keeps them, and the user's unsaved deletions are not undone."""
        for tur, anahtar in self._tur_anahtarlari.items():
            anahtar.blockSignals(True)
            anahtar.setChecked(tur not in ayarlar.kapali_turler)
            anahtar.blockSignals(False)
        self._bildirimler.blockSignals(True)
        self._bildirimler.setChecked(ayarlar.bildirimler)
        self._bildirimler.blockSignals(False)
        if not self._kaydet.isActive():
            self._sozluk.blockSignals(True)
            self._sozluk.setPlainText("\n".join(ayarlar.sozluk))
            self._sozluk.blockSignals(False)
            self._sozluk_sayisini_goster()
        else:
            bilinen = {t.casefold() for t in self._bilinen_sozluk}
            ekranda = {t.casefold() for t in temiz_sozluk(self._sozluk.toPlainText().splitlines())}
            ekle = [t for t in ayarlar.sozluk if t.casefold() not in bilinen | ekranda]
            if ekle:
                imlec = QTextCursor(self._sozluk.document())  # separate cursor: the user's stays put
                imlec.movePosition(QTextCursor.MoveOperation.End)
                bas = "\n" if self._sozluk.toPlainText() and not self._sozluk.toPlainText().endswith("\n") else ""
                imlec.insertText(bas + "\n".join(ekle))
        self._bilinen_sozluk = list(ayarlar.sozluk)

    def sozluk_kaydedilemedi(self):
        self._sozluk_durum.setText(D("ayarlar.sozluk.hata"))

    def showEvent(self, olay):
        self._gecmisi_yenile()
        if self._baslangic is not None:
            self._baslangic.blockSignals(True)
            self._baslangic.setChecked(baslangic.acik_mi())
            self._baslangic.blockSignals(False)
        if self._yigin.currentIndex() == 3:
            self.olaylari_yenile()
        super().showEvent(olay)

    def closeEvent(self, olay):
        if self._kaydet.isActive():
            self._kaydet.stop()
            self._sozlugu_kaydet()
        self.konum_degisti.emit(bytes(self.saveGeometry().toBase64()).decode("ascii"))
        super().closeEvent(olay)

    def konum_yukle(self, kayit):
        """Restore size and position (5.14.3); if the screen it was on is gone, come back to the
        visible area of the primary screen."""
        if kayit:
            self.restoreGeometry(QByteArray.fromBase64(kayit.encode("ascii")))
        if not kayit or QGuiApplication.screenAt(self.frameGeometry().center()) is None:
            alan = QGuiApplication.primaryScreen().availableGeometry()
            self.resize(min(self.width(), alan.width()), min(self.height(), alan.height()))
            self.move(alan.center() - self.rect().center())

    @staticmethod
    def _es_aralikli(yazi):
        es =QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        es.setPointSizeF(yazi.pointSizeF() * 0.95)
        return es
