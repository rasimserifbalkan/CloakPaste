"""Locked feature, clicked (proje-baslama-talimatlari.md 5.16.2): a small popover, not a modal -
the feature's name, one sentence of benefit, [Get Pro] (opens the website, no payment in the app)
and "How does it work?" (built-in help). Only ever opened by the user's click or Enter; never on
its own, never on a timer, never on first start (5.16.1, 5.16.4). Esc closes it."""

from PySide6.QtCore import QPoint, Qt, QUrl, Signal
from PySide6.QtGui import QCursor, QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from .. import baglantilar
from ..ceviri import D
from .bilesenler import Dugme, ikincil
from .gelkansoft_tema import ProRozeti

# feature (ozellikler.Ozellik value, or "genel") -> help topic for "How does it work?"
KONU = {"maskele": "02-uyari-ve-maskeleme", "geri_al": "02-uyari-ve-maskeleme", "geri_coz": "02-uyari-ve-maskeleme",
        "sozluk": "04-sozluk-ve-olaylar", "olay_gecmisi": "04-sozluk-ve-olaylar", "mcp": "05-claude-mcp",
        "genel": "06-lisans"}


class ProBalonu(QFrame):
    nasil_istendi = Signal(str)   # help topic

    def __init__(self, ozellik, ebeveyn=None):
        super().__init__(ebeveyn, Qt.WindowType.Popup)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setAccessibleName(D(f"pro.balon.{ozellik}.baslik"))
        baslik = QLabel(D(f"pro.balon.{ozellik}.baslik"))
        yazi = baslik.font()
        yazi.setBold(True)
        baslik.setFont(yazi)
        ust = QHBoxLayout()
        ust.setSpacing(8)
        ust.addWidget(baslik)
        ust.addWidget(ProRozeti())
        ust.addStretch(1)
        fayda = QLabel(D(f"pro.balon.{ozellik}.fayda"))
        fayda.setWordWrap(True)
        al = Dugme(D("pro.al"), birincil=True)
        al.clicked.connect(self._al)
        nasil = QLabel(f'<a href="#">{D("pro.nasil")}</a>')
        nasil.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        nasil.linkActivated.connect(lambda _: self._nasil(KONU[ozellik]))
        alt = QHBoxLayout()
        alt.setSpacing(16)
        alt.addWidget(al)
        alt.addWidget(nasil)
        alt.addStretch(1)
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(16, 16, 16, 16)
        duzen.setSpacing(8)
        duzen.addLayout(ust)
        duzen.addWidget(ikincil(fayda))
        duzen.addSpacing(4)
        duzen.addLayout(alt)
        self.setFixedWidth(340)
        al.setFocus()   # Enter = Get Pro; Tab reaches the help link; Esc closes (popup)

    def _al(self):
        QDesktopServices.openUrl(QUrl(baglantilar.adres("satin_al")))
        self.close()

    def _nasil(self, konu):
        self.close()
        self.nasil_istendi.emit(konu)

    def goster(self, konum=None):
        """Next to the clicked control (global point), else at the mouse; kept on screen."""
        self.adjustSize()
        nokta = konum if konum is not None else QCursor.pos()
        ekran = (QGuiApplication.screenAt(nokta) or QGuiApplication.primaryScreen()).availableGeometry()
        x = min(max(nokta.x(), ekran.left()), ekran.right() - self.width())
        y = nokta.y() + 8 if nokta.y() + 8 + self.height() <= ekran.bottom() else nokta.y() - self.height() - 8
        self.move(QPoint(x, max(y, ekran.top())))
        self.show()
