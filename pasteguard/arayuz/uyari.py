"""Bottom-right alert card. Never takes focus, so the user stays in the chat window."""

import html
from collections import Counter

from PySide6.QtCore import (QEasingCurve, QParallelAnimationGroup, QPoint, QPropertyAnimation, QRectF,
                            Qt, QTimer, Signal)
from PySide6.QtGui import QColor, QCursor, QFont, QFontDatabase, QGuiApplication, QPainter, QPalette
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from ..ceviri import D
from ..cekirdek.maskele import YER_TUTUCU
from .bilesenler import Dugme, Kapat, Rozet, ikincil, koyu_mu, vurgu, yuvarlak
from ..sistem.pencere import animasyonlar_acik
from . import tema
from .simgeler import kalkan_simgesi, renk

_GOLGE = 18        # room around the card for the drop shadow
_KENAR = 12        # distance from the screen edge
_GENISLIK = 380
_IC_SOL, _IC_SAG = 20, 16
_ONIZLEME = 200    # characters of masked preview
_KAPANMA_MS = 4000




class _Kart(QWidget):
    """Rounded card painted from palette roles, with a coloured accent strip on the left."""

    def __init__(self, ebeveyn):
        super().__init__(ebeveyn)
        self.vurgu = renk("uyari")

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        yol = yuvarlak(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 10)
        boyaci.fillPath(yol, self.palette().color(QPalette.ColorRole.Window))
        boyaci.setClipPath(yol)
        boyaci.fillRect(QRectF(0, 0, 4, self.height()), self.vurgu)
        boyaci.setClipping(False)
        kenar = self.palette().color(QPalette.ColorRole.Mid)
        kenar.setAlpha(110)
        boyaci.setPen(kenar)
        boyaci.drawPath(yol)



class _Onizleme(QLabel):
    """Monospace masked preview on a rounded AlternateBase panel."""

    def __init__(self):
        super().__init__()
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.setMargin(10)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        # A faint text-coloured wash over the card: neutral in both themes (AlternateBase is
        # navy in Fusion's dark palette).
        zemin = self.palette().color(QPalette.ColorRole.WindowText)
        zemin.setAlpha(22 if koyu_mu(self.palette()) else 12)
        boyaci.fillPath(yuvarlak(QRectF(self.rect()), 6), zemin)
        boyaci.end()
        super().paintEvent(olay)


class UyariKarti(QWidget):
    maskele_istendi = Signal()
    yoksayildi = Signal()
    geri_al_istendi = Signal()
    pro_istendi = Signal(QPoint)   # where the Pro popover should open (the clicked button)

    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._kart = _Kart(self)
        self._kart.setFixedWidth(_GENISLIK)
        golge = QGraphicsDropShadowEffect(self._kart)
        golge.setBlurRadius(28)
        golge.setOffset(0, 4)
        golge.setColor(tema.golge())
        self._kart.setGraphicsEffect(golge)
        dis = QVBoxLayout(self)
        dis.setContentsMargins(_GOLGE, _GOLGE, _GOLGE, _GOLGE)
        dis.addWidget(self._kart)

        self._simge = QLabel()
        self._baslik = QLabel()
        yazi = QFont(self._baslik.font())
        yazi.setPointSizeF(yazi.pointSizeF() * 1.25)
        yazi.setWeight(QFont.Weight.DemiBold)
        self._baslik.setFont(yazi)
        self._baslik.setWordWrap(True)
        self._alt = ikincil(QLabel())
        kapat = Kapat()
        kapat.setToolTip(D("uyari.kapat"))
        kapat.clicked.connect(self._yoksay)

        basliklar = QVBoxLayout()
        basliklar.setSpacing(2)
        basliklar.addWidget(self._baslik)
        basliklar.addWidget(self._alt)
        ust = QHBoxLayout()
        ust.setSpacing(12)
        ust.addWidget(self._simge, 0, Qt.AlignmentFlag.AlignTop)
        ust.addLayout(basliklar, 1)
        ust.addWidget(kapat, 0, Qt.AlignmentFlag.AlignTop)

        self._rozet_kutusu = QWidget()
        self._rozet_satirlari = QVBoxLayout(self._rozet_kutusu)
        self._rozet_satirlari.setContentsMargins(0, 0, 0, 0)
        self._rozet_satirlari.setSpacing(6)

        self._onizleme_etiket = ikincil(QLabel(D("uyari.onizleme")))
        self._onizleme = _Onizleme()
        self._not = ikincil(QLabel(D("uyari.gecmis")))

        self._yoksay_d = Dugme(D("uyari.yoksay"), odak=False)
        self._yoksay_d.clicked.connect(self._yoksay)
        self._maskele_d = Dugme(D("uyari.maskele"), birincil=True, odak=False)
        self._maskele_d.clicked.connect(self.maskele_istendi)
        self._pro_d = Dugme(D("uyari.pro"), birincil=True, odak=False)
        self._pro_d.clicked.connect(self._pro)
        self._geri_al_d = Dugme(D("maskelendi.geri_al"), odak=False)
        self._geri_al_d.clicked.connect(self.geri_al_istendi)
        dugmeler = QHBoxLayout()
        dugmeler.setSpacing(8)
        dugmeler.addStretch(1)
        for d in (self._geri_al_d, self._yoksay_d, self._maskele_d, self._pro_d):
            dugmeler.addWidget(d)

        ic = QVBoxLayout(self._kart)
        ic.setContentsMargins(_IC_SOL, 16, _IC_SAG, 16)
        ic.setSpacing(10)
        ic.addLayout(ust)
        ic.addWidget(self._rozet_kutusu)
        ic.addWidget(self._onizleme_etiket)
        ic.addWidget(self._onizleme)
        ic.addWidget(self._not)
        ic.addSpacing(2)
        ic.addLayout(dugmeler)

        self._kapanma = QTimer(self, singleShot=True, interval=_KAPANMA_MS)
        self._kapanma.timeout.connect(self.hide)
        self._kapanma_bekliyor = False
        self._animasyon = None
        self._uyari_modunda = False
        self._uyari_parcalari = (self._rozet_kutusu, self._onizleme_etiket, self._onizleme,
                                 self._yoksay_d, self._maskele_d, self._pro_d)

    # -- states --------------------------------------------------------------

    def uyar(self, hedef_adi, metin, bulgular, maskeli, gecmis_acik, pro=True):
        """Free: the same warning, but masking is offered as a Pro feature."""
        self._kapanma.stop()
        self._kart.vurgu = renk("uyari")
        self._simge.setPixmap(kalkan_simgesi("uyari").pixmap(40, 40))
        sayi = len(bulgular)
        self._baslik.setText(D("uyari.baslik.bir" if sayi == 1 else "uyari.baslik.cok", sayi=sayi))
        self._alt.setText(D("uyari.alt.hedef", hedef=hedef_adi) if hedef_adi else D("uyari.alt.genel"))
        self._rozetleri_kur(Counter(b.tur for b in bulgular).most_common())
        self._onizleme.setText(self._onizleme_html(maskeli))
        self._onizleme_etiket.setText(D("uyari.onizleme" if pro else "uyari.onizleme.pro"))
        for w in self._uyari_parcalari:
            w.show()
        self._maskele_d.setVisible(pro)
        self._pro_d.setVisible(not pro)
        self._not.setVisible(gecmis_acik)
        self._geri_al_d.hide()
        self._uyari_modunda = True
        self._goster()

    def maskelendi(self, sayi):
        self._kart.vurgu = renk("etkin")
        self._simge.setPixmap(kalkan_simgesi("etkin").pixmap(40, 40))
        self._baslik.setText(D("maskelendi.baslik"))
        self._alt.setText(D("maskelendi.alt", sayi=sayi))
        self._uyari_modunda = False
        for w in self._uyari_parcalari:
            w.hide()
        self._geri_al_d.show()
        self._goster()
        self._kapanma.start()

    def bilgi(self, baslik, alt):
        """Short neutral message (e.g. clipboard changed meanwhile); closes by itself."""
        self._kart.vurgu = self.palette().color(QPalette.ColorRole.Mid)
        self._simge.setPixmap(kalkan_simgesi("uyari").pixmap(40, 40))
        self._baslik.setText(baslik)
        self._alt.setText(alt)
        self._uyari_modunda = False
        for w in (*self._uyari_parcalari, self._geri_al_d, self._not):
            w.hide()
        self._goster()
        self._kapanma.start()

    def uyari_acik(self):
        """True while the warning (not the result or info state) is on screen."""
        return self.isVisible() and self._uyari_modunda

    # -- helpers -------------------------------------------------------------

    def _rozetleri_kur(self, turler):
        """Chips wrap onto a new row when the card is full."""
        while (satir := self._rozet_satirlari.takeAt(0)) is not None:
            duzen = satir.layout()
            while (oge := duzen.takeAt(0)) is not None:
                if oge.widget():
                    oge.widget().deleteLater()
            duzen.deleteLater()
        sigan = _GENISLIK - _IC_SOL - _IC_SAG
        satir, dolu = None, sigan
        for tur, n in turler:
            rozet = Rozet(D(f"tur.{tur}"), n)
            if dolu + rozet.width() > sigan:
                satir = QHBoxLayout()
                satir.setSpacing(6)
                satir.addStretch(1)
                self._rozet_satirlari.addLayout(satir)
                dolu = 0
            satir.insertWidget(satir.count() - 1, rozet)
            dolu += rozet.width() + 6

    def _onizleme_html(self, maskeli):
        duz = " ".join(maskeli.split())
        if len(duz) > _ONIZLEME:
            duz = duz[:_ONIZLEME].rstrip() + "…"
        renk = vurgu(self.palette()).name()
        parcalar, konum = [], 0
        for m in YER_TUTUCU.finditer(duz):
            parcalar.append(html.escape(duz[konum:m.start()]))
            parcalar.append(f'<b style="color:{renk}">{html.escape(m.group(0))}</b>')
            konum = m.end()
        parcalar.append(html.escape(duz[konum:]))
        return "".join(parcalar)

    def _yoksay(self):
        self.hide()
        self.yoksayildi.emit()

    def _pro(self):
        konum = self._pro_d.mapToGlobal(self._pro_d.rect().topLeft())
        self.hide()
        self.pro_istendi.emit(konum)

    def _hedef_konum(self):
        ekran = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        alan = ekran.availableGeometry()
        return QPoint(alan.right() - self.width() - _KENAR + _GOLGE,
                      alan.bottom() - self.height() - _KENAR + _GOLGE)

    def _goster(self):
        self._kart.update()
        self.adjustSize()
        hedef = self._hedef_konum()
        if self.isVisible():
            self.move(hedef)
            return
        if not animasyonlar_acik():          # Windows animation effects off: appear at once (5.15.2)
            self._animasyon = QParallelAnimationGroup(self)
            self.move(hedef)
            self.setWindowOpacity(1.0)
            self.show()
            return
        self.move(hedef + QPoint(0, 14))
        self.setWindowOpacity(0.0)
        self.show()
        grup = QParallelAnimationGroup(self)
        for ozellik, bitis in ((b"pos", hedef), (b"windowOpacity", 1.0)):
            a = QPropertyAnimation(self, ozellik, self)
            a.setDuration(180)
            a.setEndValue(bitis)
            a.setEasingCurve(QEasingCurve.Type.OutCubic)
            grup.addAnimation(a)
        self._animasyon = grup
        grup.start()

    def enterEvent(self, olay):
        self._kapanma_bekliyor = self._kapanma.isActive()
        self._kapanma.stop()

    def leaveEvent(self, olay):
        if self._kapanma_bekliyor:
            self._kapanma.start()
