"""UI strings. Every user-visible text comes from diller/<kod>.json via D()."""

import json
from pathlib import Path

DILLER = Path(__file__).parent / "diller"
_metin = {}
_yedek = {}
_kod = "en"


def _oku(kod):
    return json.loads((DILLER / f"{kod}.json").read_text(encoding="utf-8"))


def yukle(kod):
    """Missing keys fall back to English, then to the raw key."""
    global _metin, _yedek, _kod
    _yedek = _oku("en")
    _kod = kod if (DILLER / f"{kod}.json").exists() else "en"
    _metin = _oku(_kod)


def etkin_dil():
    return _kod


def diller():
    return sorted(p.stem for p in DILLER.glob("*.json"))


def qt_ceviri_klasorleri():
    """Where qtbase_<code>.qm can be: Qt's own translations folder (source run), then the PySide6
    package folder, where the release build puts them (araclar/derle.py)."""
    import PySide6
    from PySide6.QtCore import QLibraryInfo
    return [Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)), Path(PySide6.__file__).parent / "translations"]


def qt_ceviri_yukle(uygulama, kod):
    """Qt's own texts (the OK button, a text field's Cut/Copy/Paste menu) in the app's language, not
    the system's. Returns the translator or None; English needs none."""
    import logging
    from PySide6.QtCore import QTranslator
    if kod == "en":   # Qt's source texts are English; the release build ships no qtbase_en.qm
        return None
    cevirmen = QTranslator(uygulama)
    for klasor in qt_ceviri_klasorleri():
        if cevirmen.load(f"qtbase_{kod}", str(klasor)):
            uygulama.installTranslator(cevirmen)
            return cevirmen
    logging.getLogger(__name__).warning("qt translation missing: %s", kod)
    return None


_qt_cevirmen = None   # the Qt translator installed by arayuz_dili, replaced when the language changes


def arayuz_dili(uygulama, kod):
    """Apply a UI language in one place: our texts, Qt's default locale (5.11: numbers, prices and dates in
    the UI language, not the system's: a Turkish UI on English Windows showed "19.99") and Qt's own texts.
    Used by main.py and by the screenshot tools, so both show what the product shows."""
    global _qt_cevirmen
    from PySide6.QtCore import QLocale
    yukle(kod)
    QLocale.setDefault(QLocale(etkin_dil()))
    if _qt_cevirmen is not None:
        uygulama.removeTranslator(_qt_cevirmen)
    _qt_cevirmen = qt_ceviri_yukle(uygulama, etkin_dil())


def dil_sec(tercih):
    """Settings choice ("sistem", "tr", "en") -> language code. "sistem" follows the Windows
    display language; numbers and dates always follow QLocale()."""
    if tercih in diller():
        return tercih
    from PySide6.QtCore import QLocale
    for dil in QLocale.system().uiLanguages():
        kod = dil.split("-")[0].lower()
        if kod in diller():
            return kod
    return "en"


def D(anahtar, **alanlar):
    metin = _metin.get(anahtar) or _yedek.get(anahtar) or anahtar
    return metin.format(**alanlar) if alanlar else metin
