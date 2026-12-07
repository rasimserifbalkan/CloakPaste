"""Built-in offline help (proje-baslama-talimatlari.md 5.14.6): pasteguard/yardim/<lang>/*.md shown
with QTextBrowser, which draws Markdown itself (no extra dependency, no JavaScript, no CHM).
F1 opens the topic of the page the user is on. The same text is published on the website."""

from pathlib import Path

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

from .. import baglantilar
from ..ceviri import D, etkin_dil
from .simgeler import uygulama_simgesi

KLASOR = Path(__file__).resolve().parent.parent / "yardim"
YENILIKLER = "yenilikler"


def klasor(dil=None):
    k = KLASOR / (dil or etkin_dil())
    return k if k.is_dir() else KLASOR / "en"


def konular(dil=None):
    """[(stem, title)] in file order; the title is the first Markdown heading."""
    sonuc = []
    for yol in sorted(klasor(dil).glob("*.md")):
        if yol.stem == YENILIKLER:
            continue
        ilk = yol.read_text(encoding="utf-8").splitlines()[0]
        sonuc.append((yol.stem, ilk.lstrip("# ").strip()))
    return sonuc


class YardimPenceresi(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(D("yardim.baslik"))
        self.setWindowIcon(uygulama_simgesi())
        self.resize(900, 620)
        self.setMinimumSize(640, 420)
        self._liste = QListWidget()
        self._liste.setAccessibleName(D("yardim.baslik"))
        self._liste.setMaximumWidth(300)
        self._liste.setWordWrap(True)
        for stem, baslik in konular():
            oge = QListWidgetItem(baslik)
            oge.setData(Qt.ItemDataRole.UserRole, stem)
            self._liste.addItem(oge)
        self._metin = QTextBrowser()
        self._metin.setOpenExternalLinks(True)
        self._metin.setSearchPaths([str(klasor())])
        self._metin.sourceChanged.connect(self._kaynak_degisti)
        self._liste.currentItemChanged.connect(self._secildi)
        cevrimici = QLabel(D("yardim.cevrimici", adres=f'<a href="{baglantilar.adres("rehber")}">'
                                                         f'{baglantilar.adres("rehber")}</a>'))
        cevrimici.setOpenExternalLinks(True)
        sag = QVBoxLayout()
        sag.addWidget(self._metin, 1)
        sag.addWidget(cevrimici)
        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(16, 16, 16, 16)
        duzen.setSpacing(16)
        duzen.addWidget(self._liste)
        duzen.addLayout(sag, 1)

    def konu_ac(self, stem):
        for i in range(self._liste.count()):
            if self._liste.item(i).data(Qt.ItemDataRole.UserRole) == stem:
                self._liste.setCurrentRow(i)
                return
        self._liste.setCurrentRow(0)

    def _secildi(self, oge, _onceki):
        if oge is None:
            return
        yol = klasor() / f"{oge.data(Qt.ItemDataRole.UserRole)}.md"
        if self._metin.source().toLocalFile() != str(yol):
            self._metin.setSource(QUrl.fromLocalFile(str(yol)), QTextDocument.ResourceType.MarkdownResource)

    def _kaynak_degisti(self, adres):
        """A link inside a topic ("Next: ...") selects that topic in the list too."""
        stem = Path(adres.toLocalFile()).stem
        for i in range(self._liste.count()):
            if self._liste.item(i).data(Qt.ItemDataRole.UserRole) == stem and self._liste.currentRow() != i:
                self._liste.blockSignals(True)
                self._liste.setCurrentRow(i)
                self._liste.blockSignals(False)


class YeniliklerPenceresi(QDialog):
    """Once, on the first start after an update; closable, never repeated (5.14.6)."""

    def __init__(self, surum, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setWindowTitle(D("yenilikler.baslik", surum=surum))
        self.setWindowIcon(uygulama_simgesi())
        self.resize(560, 420)
        metin = QTextBrowser()
        metin.setOpenExternalLinks(True)
        yol = klasor() / f"{YENILIKLER}.md"
        metin.setMarkdown(yol.read_text(encoding="utf-8") if yol.exists() else "")
        dugmeler = QDialogButtonBox()
        dugmeler.addButton(D("yenilikler.kapat"), QDialogButtonBox.ButtonRole.AcceptRole)
        dugmeler.accepted.connect(self.accept)
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(16, 16, 16, 16)
        duzen.addWidget(metin, 1)
        duzen.addWidget(dugmeler)
