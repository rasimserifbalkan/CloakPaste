"""About (proje-baslama-talimatlari.md 5.10): product name, version, (c) Gelkansoft, support
address, privacy and third-party license pages (in the UI language), open log folder."""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout

from .. import AD, SURUM, baglantilar
from ..ceviri import D
from ..sistem import paket
from .bilesenler import Dugme, ikincil
from .simgeler import uygulama_simgesi


def _baglanti(metin, adres):
    etiket = QLabel(f'<a href="{adres}">{metin}</a>')
    etiket.setOpenExternalLinks(True)
    etiket.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    return etiket


class HakkindaPenceresi(QDialog):
    def __init__(self, lisans_durumu, log_klasoru, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setWindowTitle(D("hakkinda.baslik"))
        self.setWindowIcon(uygulama_simgesi())
        simge = QLabel()
        simge.setPixmap(uygulama_simgesi().pixmap(48, 48))
        ad = QLabel(AD)
        yazi = ad.font()
        yazi.setPointSizeF(yazi.pointSizeF() * 1.4)
        yazi.setBold(True)
        ad.setFont(yazi)
        tanim = QLabel(D("hakkinda.tanim"))
        tanim.setWordWrap(True)

        ust = QHBoxLayout()
        ust.setSpacing(16)
        ust.addWidget(simge, 0, Qt.AlignmentFlag.AlignTop)
        bilgi = QVBoxLayout()
        bilgi.setSpacing(4)
        bilgi.addWidget(ad)
        bilgi.addWidget(ikincil(QLabel(D("hakkinda.surum", surum=SURUM))))
        bilgi.addWidget(ikincil(QLabel(D("hakkinda.lisans", durum=lisans_durumu))))
        ust.addLayout(bilgi, 1)

        baglantilar_ = QVBoxLayout()
        baglantilar_.setSpacing(4)
        baglantilar_.addWidget(_baglanti(D("hakkinda.destek", eposta=baglantilar.DESTEK_EPOSTA),
                                         baglantilar.destek_postasi()))
        baglantilar_.addWidget(_baglanti(D("hakkinda.gizlilik"), baglantilar.adres("gizlilik")))
        baglantilar_.addWidget(_baglanti(D("hakkinda.lisanslar"), baglantilar.adres("lisanslar")))

        log = Dugme(D("hakkinda.log"))
        log.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(paket.disaridan_yol(log_klasoru)))))
        kapat = Dugme(D("hakkinda.kapat"), birincil=True)
        kapat.clicked.connect(self.accept)
        kapat.setFocus()   # Enter closes (5.14.4: Enter = the default button)
        alt = QHBoxLayout()
        alt.addWidget(log)
        alt.addStretch(1)
        alt.addWidget(kapat)

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 24, 24, 16)
        duzen.setSpacing(16)
        duzen.addLayout(ust)
        duzen.addWidget(tanim)
        duzen.addLayout(baglantilar_)
        veri = ikincil(QLabel(D("hakkinda.veri")))   # 5.16.8: true to the code (no telemetry)
        veri.setWordWrap(True)
        duzen.addWidget(veri)
        duzen.addWidget(ikincil(QLabel(D("hakkinda.telif"))))
        duzen.addLayout(alt)
        self.setMinimumWidth(440)
