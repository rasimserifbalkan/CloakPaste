"""Shared painted widgets. Colours come from palette roles (no stylesheets), so every widget
follows a light/dark switch."""

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..sistem.pencere import animasyonlar_acik
from .gelkansoft_tema import etkin_belirtecler
from .simgeler import renk


def ikincil(etiket):
    etiket.setForegroundRole(QPalette.ColorRole.PlaceholderText)
    etiket.setWordWrap(True)
    return etiket


def vurgu(pal=None):
    """Accent for small text and fills: the Gelkansoft "vurgu_dolgu" token (5.5:1 on the page,
    5.15.2). From the shared theme, not a palette role: the shared palette's Highlight is the pale
    selection background, and the alert card (never focused) would read the Inactive group."""
    return QColor(etkin_belirtecler().vurgu_dolgu)


def vurgu_ince():
    """Thin accent (selection bar, focus): the "vurgu" token."""
    return QColor(etkin_belirtecler().vurgu)


def koyu_mu(pal):
    return pal.color(QPalette.ColorRole.Window).lightness() < 128


def odak_halkasi(boyaci, pal, yol):
    """Keyboard focus ring (5.14.4): text colour, so it shows on filled and outlined controls alike."""
    boyaci.save()
    renk = pal.color(QPalette.ColorRole.WindowText)
    renk.setAlpha(210)
    boyaci.setPen(QPen(renk, 1.6))
    boyaci.setBrush(Qt.BrushStyle.NoBrush)
    boyaci.drawPath(yol)
    boyaci.restore()


def yuvarlak(alan, yaricap):
    yol = QPainterPath()
    yol.addRoundedRect(alan, yaricap, yaricap)
    return yol


class Rozet(QWidget):
    """Pill with a dot, finding type and count."""

    def __init__(self, metin, sayi, renk_=None, ebeveyn=None):
        super().__init__(ebeveyn)
        self._renk = QColor(renk_) if renk_ is not None else renk("uyari")
        self._metin = metin
        self._sayi = str(sayi)
        yazi = QFont(self.font())
        yazi.setPointSizeF(yazi.pointSizeF() * 0.92)
        self.setFont(yazi)
        self._kalin = QFont(yazi)
        self._kalin.setBold(True)
        fm = self.fontMetrics()
        self.setFixedSize(fm.horizontalAdvance(metin) + QFontMetrics(self._kalin).horizontalAdvance(self._sayi) + 36,
                          fm.height() + 10)

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        alan = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        zemin = QColor(self._renk)
        zemin.setAlpha(38)
        boyaci.setPen(Qt.PenStyle.NoPen)
        boyaci.setBrush(zemin)
        boyaci.drawRoundedRect(alan, alan.height() / 2, alan.height() / 2)
        boyaci.setBrush(self._renk)
        boyaci.drawEllipse(QRectF(6.5, alan.center().y() - 3.5, 7, 7))
        boyaci.setPen(self.palette().color(QPalette.ColorRole.WindowText))
        metin_alani = alan.adjusted(19, 0, -9, 0)
        boyaci.drawText(metin_alani, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._metin)
        boyaci.setFont(self._kalin)
        boyaci.drawText(metin_alani, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self._sayi)


class Dugme(QAbstractButton):
    """Rounded button. Primary: filled with the Gelkansoft primary fill (one per window, 5.15.3);
    secondary: outlined."""

    def __init__(self, metin, birincil=False, ebeveyn=None, odak=True):
        """odak=False only on the alert card, which must never take the focus from the
        window the user is typing in; everywhere else buttons are reachable with Tab (5.14.4)."""
        super().__init__(ebeveyn)
        self.setText(metin)
        self.setAccessibleName(metin)
        self._birincil = birincil
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus if odak else Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        if birincil:
            yazi = QFont(self.font())
            yazi.setWeight(QFont.Weight.DemiBold)
            self.setFont(yazi)

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(max(84, fm.horizontalAdvance(self.text()) + 32), fm.height() + 14)

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        yol = yuvarlak(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6)
        uzerinde = self.underMouse()
        if self._birincil:
            zemin = vurgu()
            if self.isDown():
                zemin = zemin.darker(115)
            elif uzerinde:
                zemin = zemin.lighter(112)
            boyaci.fillPath(yol, zemin)
            boyaci.setPen(QColor(etkin_belirtecler().vurgu_dolgu_metin))
        else:
            if uzerinde or self.isDown():
                zemin = pal.color(QPalette.ColorRole.WindowText)
                zemin.setAlpha(40 if self.isDown() else 20)
                boyaci.fillPath(yol, zemin)
            kenar = pal.color(QPalette.ColorRole.WindowText)  # Mid is near-invisible on dark Fusion
            kenar.setAlpha(70)
            boyaci.setPen(kenar)
            boyaci.drawPath(yol)
            boyaci.setPen(pal.color(QPalette.ColorRole.ButtonText))
        boyaci.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())
        if self.hasFocus():
            odak_halkasi(boyaci, pal, yol)

    def keyPressEvent(self, olay):
        if olay.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.animateClick()
        else:
            super().keyPressEvent(olay)


class Kapat(QAbstractButton):
    """Thin X that turns into a soft circle on hover; the style's title-bar icon looks boxy
    under Fusion."""

    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setFixedSize(26, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        if self.underMouse():
            zemin = pal.color(QPalette.ColorRole.WindowText)
            zemin.setAlpha(28)
            boyaci.setBrush(zemin)
            boyaci.setPen(Qt.PenStyle.NoPen)
            boyaci.drawEllipse(QRectF(self.rect()))
        kalem = QPen(pal.color(QPalette.ColorRole.WindowText if self.underMouse()
                               else QPalette.ColorRole.PlaceholderText), 1.4)
        kalem.setCapStyle(Qt.PenCapStyle.RoundCap)
        boyaci.setPen(kalem)
        c, r = QRectF(self.rect()).center(), 4.5
        boyaci.drawLine(QPointF(c.x() - r, c.y() - r), QPointF(c.x() + r, c.y() + r))
        boyaci.drawLine(QPointF(c.x() - r, c.y() + r), QPointF(c.x() + r, c.y() - r))



class Anahtar(QAbstractButton):
    """On/off switch (Windows 11 look). Replaces QCheckBox: Fusion's dark theme draws an empty
    check box almost invisibly."""

    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedSize(44, 24)
        self._konum = 0.0
        self._animasyon = QVariantAnimation(self, duration=140, easingCurve=QEasingCurve.Type.OutCubic)
        self._animasyon.valueChanged.connect(self._konum_ayarla)
        self.toggled.connect(self._kaydir)

    def _konum_ayarla(self, deger):
        self._konum = deger
        self.update()

    def _kaydir(self, acik):
        if not self.isVisible() or not animasyonlar_acik():
            self._konum_ayarla(1.0 if acik else 0.0)
            return
        self._animasyon.stop()
        self._animasyon.setStartValue(self._konum)
        self._animasyon.setEndValue(1.0 if acik else 0.0)
        self._animasyon.start()

    def setChecked(self, acik):
        super().setChecked(acik)
        self._konum_ayarla(1.0 if acik else 0.0)

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        alan = QRectF(self.rect()).adjusted(3, 3, -3, -3)   # room for the focus ring
        r = alan.height() / 2
        vurgu_rengi = vurgu()
        metin_rengi = pal.color(QPalette.ColorRole.WindowText)
        if self.isChecked():
            boyaci.setPen(Qt.PenStyle.NoPen)
            boyaci.setBrush(vurgu_rengi.lighter(110) if self.underMouse() else vurgu_rengi)
            dugme = QColor(etkin_belirtecler().vurgu_dolgu_metin)
        else:
            if self.underMouse():
                zemin = QColor(metin_rengi)
                zemin.setAlpha(18)
                boyaci.setBrush(zemin)
            else:
                boyaci.setBrush(Qt.BrushStyle.NoBrush)
            boyaci.setPen(QPen(metin_rengi, 1.2))
            dugme = metin_rengi
        boyaci.drawRoundedRect(alan, r, r)
        yaricap = r - 4 if not self.isDown() else r - 3
        x = alan.left() + r + (alan.width() - 2 * r) * self._konum
        boyaci.setPen(Qt.PenStyle.NoPen)
        boyaci.setBrush(dugme)
        boyaci.drawEllipse(QPointF(x, alan.center().y()), yaricap, yaricap)
        if self.hasFocus():
            odak_halkasi(boyaci, pal, yuvarlak(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), r + 1))


def yuzey(pal):
    """Card surface: Base in light themes; a step lighter than Window in dark ones."""
    if koyu_mu(pal):
        return pal.color(QPalette.ColorRole.Window).lighter(135)
    return pal.color(QPalette.ColorRole.Base)


def _yuzey_ciz(widget, yaricap=8):
    boyaci = QPainter(widget)
    boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
    yol = yuvarlak(QRectF(widget.rect()).adjusted(0.5, 0.5, -0.5, -0.5), yaricap)
    boyaci.fillPath(yol, yuzey(widget.palette()))
    kenar = widget.palette().color(QPalette.ColorRole.Mid)
    kenar.setAlpha(90)
    boyaci.setPen(kenar)
    boyaci.drawPath(yol)
    return boyaci


class Panel(QWidget):
    """Rounded surface holding rows separated by hairlines."""

    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self._duzen = QVBoxLayout(self)
        self._duzen.setContentsMargins(0, 0, 0, 0)
        self._duzen.setSpacing(0)

    def ekle(self, widget):
        if self._duzen.count():
            self._duzen.addWidget(_Cizgi())
        self._duzen.addWidget(widget)
        return widget

    def paintEvent(self, olay):
        _yuzey_ciz(self)


class _Cizgi(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(1)

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        renk = self.palette().color(QPalette.ColorRole.Mid)
        renk.setAlpha(70)
        boyaci.fillRect(self.rect().adjusted(16, 0, -16, 0), renk)


class AyarSatiri(QWidget):
    """Title and description on the left, a control on the right."""

    def __init__(self, baslik, aciklama, kontrol, ebeveyn=None):
        super().__init__(ebeveyn)
        self.baslik = QLabel(baslik)
        self.aciklama = ikincil(QLabel(aciklama))
        metinler = QVBoxLayout()
        metinler.setSpacing(2)
        metinler.addWidget(self.baslik)
        metinler.addWidget(self.aciklama)
        self.aciklama.setVisible(bool(aciklama))
        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(16, 12, 16, 12)
        duzen.setSpacing(16)
        duzen.addLayout(metinler, 1)
        duzen.addWidget(kontrol, 0, Qt.AlignmentFlag.AlignVCenter)
        kontrol.setAccessibleName(baslik)          # screen readers name the switch (5.14.4)
        kontrol.setAccessibleDescription(aciklama)


class OzetKarti(QWidget):
    """Big number with a caption and a coloured dot."""

    def __init__(self, etiket, renk, ebeveyn=None):
        super().__init__(ebeveyn)
        self._renk = QColor(renk)
        self.sayi = QLabel("0")
        yazi = QFont(self.sayi.font())
        yazi.setPointSizeF(yazi.pointSizeF() * 2.1)
        yazi.setWeight(QFont.Weight.DemiBold)
        self.sayi.setFont(yazi)
        self.etiket = ikincil(QLabel(etiket))
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(18, 14, 16, 14)
        duzen.setSpacing(0)
        duzen.addWidget(self.sayi)
        duzen.addWidget(self.etiket)

    def paintEvent(self, olay):
        boyaci = _yuzey_ciz(self)
        boyaci.setPen(Qt.PenStyle.NoPen)
        boyaci.setBrush(self._renk)
        boyaci.drawEllipse(QPointF(self.width() - 18, 18), 4, 4)


class GezinmeDugmesi(QAbstractButton):
    """Sidebar entry: soft fill when hovered, accent bar and fill when selected."""

    def __init__(self, metin, rozet_metni="", ebeveyn=None):
        super().__init__(ebeveyn)
        self.setText(metin)
        self._rozet_metni = rozet_metni
        self._rozet = False
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(fm.horizontalAdvance(self.text()) + 40, fm.height() + 16)

    def pro_rozeti(self, goster):
        """Small "Pro" pill at the right: the feature exists but needs Pro (§A.1)."""
        self._rozet = goster
        self.update()

    def paintEvent(self, olay):
        boyaci = QPainter(self)
        boyaci.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        alan = QRectF(self.rect()).adjusted(0.5, 1.5, -0.5, -1.5)
        if self._rozet:
            yazi = QFont(self.font())
            yazi.setPointSizeF(yazi.pointSizeF() * 0.8)
            yazi.setWeight(QFont.Weight.DemiBold)
            fm = QFontMetrics(yazi)
            g = fm.horizontalAdvance(self._rozet_metni) + 12
            hap = QRectF(alan.right() - g - 8, alan.center().y() - fm.height() / 2 - 1, g, fm.height() + 2)
            b = etkin_belirtecler()
            boyaci.setPen(Qt.PenStyle.NoPen)
            boyaci.setBrush(QColor(b.vurgu_acik))
            boyaci.drawRoundedRect(hap, hap.height() / 2, hap.height() / 2)
            boyaci.setFont(yazi)
            boyaci.setPen(QColor(b.vurgu_dolgu))
            boyaci.drawText(hap, Qt.AlignmentFlag.AlignCenter, self._rozet_metni)
        if self.isChecked() or self.underMouse():
            zemin = pal.color(QPalette.ColorRole.WindowText)
            zemin.setAlpha(22 if self.isChecked() else 11)
            boyaci.fillPath(yuvarlak(alan, 6), zemin)
        if self.isChecked():
            boyaci.setPen(Qt.PenStyle.NoPen)
            boyaci.setBrush(vurgu_ince())
            boyaci.drawRoundedRect(QRectF(alan.left(), alan.center().y() - 8, 3, 16), 1.5, 1.5)
        yazi = QFont(self.font())
        if self.isChecked():
            yazi.setWeight(QFont.Weight.DemiBold)
        boyaci.setFont(yazi)
        boyaci.setPen(pal.color(QPalette.ColorRole.WindowText))
        boyaci.drawText(alan.adjusted(14, 0, -8, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
