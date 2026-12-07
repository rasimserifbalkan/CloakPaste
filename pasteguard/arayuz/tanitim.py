"""First start (proje-baslama-talimatlari.md 5.14.7): at most three steps, skippable; the first
step does something useful (start with Windows). No Pro offer, no account, no email."""

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from ..ceviri import D
from ..sistem.pencere import pano_gecmisi_acik
from .bilesenler import Dugme, Panel, ikincil
from .baslangic_satiri import baslangic_satiri
from .simgeler import uygulama_simgesi

ADIM = 3


def _sayfa(baslik, metin, *ekler):
    s = QWidget()
    duzen = QVBoxLayout(s)
    duzen.setContentsMargins(0, 0, 0, 0)
    duzen.setSpacing(12)
    b = QLabel(baslik)
    yazi = b.font()
    yazi.setPointSizeF(yazi.pointSizeF() * 1.25)
    yazi.setBold(True)
    b.setFont(yazi)
    m = QLabel(metin)
    m.setWordWrap(True)
    duzen.addWidget(b)
    duzen.addWidget(m)
    for e in ekler:
        duzen.addWidget(e)
    duzen.addStretch(1)
    return s


class TanitimPenceresi(QDialog):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setWindowTitle(D("tanitim.baslik"))
        self.setWindowIcon(uygulama_simgesi())
        self.setMinimumSize(520, 340)

        panel = Panel()
        satir, self.baslangic = baslangic_satiri()   # switch None in the Store build
        panel.ekle(satir)

        gecmis_acik = pano_gecmisi_acik()
        ekler = []
        if gecmis_acik:
            ac = Dugme(D("ayarlar.gecmis.ac"))
            ac.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("ms-settings:clipboard")))
            satir = QHBoxLayout()
            satir.addWidget(ac)
            satir.addStretch(1)
            kutu = QWidget()
            kutu.setLayout(satir)
            ekler.append(kutu)

        self._yigin = QStackedWidget()
        self._yigin.addWidget(_sayfa(D("tanitim.1.baslik"), D("tanitim.1.metin"), panel))
        self._yigin.addWidget(_sayfa(D("tanitim.2.baslik"),
                                     D("tanitim.2.acik" if gecmis_acik else "tanitim.2.kapali"), *ekler))
        self._yigin.addWidget(_sayfa(D("tanitim.3.baslik"), D("tanitim.3.metin")))

        self._adim = ikincil(QLabel())
        self._atla = Dugme(D("tanitim.atla"))
        self._atla.clicked.connect(self.reject)
        self._geri = Dugme(D("tanitim.geri"))
        self._geri.clicked.connect(lambda: self._git(-1))
        self._ileri = Dugme(D("tanitim.ileri"), birincil=True)
        self._ileri.clicked.connect(lambda: self._git(1))
        alt = QHBoxLayout()
        alt.addWidget(self._adim)
        alt.addStretch(1)
        for d in (self._atla, self._geri, self._ileri):
            alt.addWidget(d)

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 24, 24, 16)
        duzen.setSpacing(16)
        duzen.addWidget(self._yigin, 1)
        duzen.addLayout(alt)
        self._goster(0)
        self._ileri.setFocus()

    def _git(self, yon):
        i = self._yigin.currentIndex() + yon
        if i >= ADIM:
            self.accept()
            return
        self._goster(max(0, i))

    def _goster(self, i):
        self._yigin.setCurrentIndex(i)
        self._adim.setText(D("tanitim.adim", n=i + 1, toplam=ADIM))
        self._geri.setVisible(i > 0)
        self._atla.setVisible(i < ADIM - 1)
        self._ileri.setText(D("tanitim.bitti" if i == ADIM - 1 else "tanitim.ileri"))
        self._ileri.setAccessibleName(self._ileri.text())
