import json
import re
from pathlib import Path

from pasteguard.cekirdek.desenler import TURLER
from pasteguard.lisans_istemcisi.lisans import Durum
from pasteguard.cekirdek.olaylar import OLAYLAR
from pasteguard.lisans_istemcisi.etkinlestirme import REDDEDEN
from pasteguard.cekirdek.hedef import ADRESLER, MASAUSTU, SITELER

KOK = Path(__file__).parent.parent / "pasteguard"


def _oku(kod):
    return json.loads((KOK / "diller" / f"{kod}.json").read_text(encoding="utf-8"))


def test_anahtar_kumeleri_esit():
    assert set(_oku("tr")) == set(_oku("en"))


def test_yer_tutucular_esit():
    tr, en = _oku("tr"), _oku("en")
    for k in tr:
        assert set(re.findall(r"\{(\w+)\}", tr[k])) == set(re.findall(r"\{(\w+)\}", en[k])), k


def test_koddaki_anahtarlar_var():
    anahtarlar = set(_oku("tr"))
    kullanilan = set()
    for dosya in KOK.rglob("*.py"):
        kullanilan |= set(re.findall(r'\bD\(\s*"([a-z_.]+)"', dosya.read_text(encoding="utf-8")))
    # Keys built at runtime: f"tur.{...}", f"hedef.{...}", f"tepsi.ipucu.{durum}", f"menu.durum.{durum}"
    kullanilan |= {f"tur.{t}" for t in TURLER} | {f"ornek.{t}" for t in TURLER}
    kullanilan |= {f"olay.{o}" for o in OLAYLAR}
    kullanilan |= {f"hedef.{h}" for h in {ai for ai, _ in MASAUSTU.values()} | set(SITELER.values()) | set(ADRESLER.values())}
    kullanilan.add("hedef.mcp")  # events written by the MCP server
    kullanilan |= {f"lisans.{a}.{d.value}" for d in Durum for a in ("durum", "detay")}
    kullanilan |= {f"lisans.red.{r}" for r in REDDEDEN}
    kullanilan |= {"lisans.mesaj.gecersiz", "lisans.mesaj.kaldirildi", "lisans.mesaj.ulasilamadi", "lisans.mesaj.koltuk_dolu"}
    for durum in ("etkin", "bulgu", "duraklatildi"):
        kullanilan |= {f"tepsi.ipucu.{durum}", f"menu.durum.{durum}"}
    assert kullanilan - anahtarlar == set()


def test_qt_kendi_metinleri_uygulama_dilinde():
    """1.0.1 shipped without qtbase_tr.qm: Qt's own texts (OK, a text field's context menu) stayed
    English in a Turkish UI, and the code picked the system language, not the app's."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtWidgets import QApplication
    from pasteguard import ceviri
    app = QApplication.instance() or QApplication([])
    cevirmen = ceviri.qt_ceviri_yukle(app, "tr")
    try:
        assert cevirmen is not None
        assert QCoreApplication.translate("QPlatformTheme", "OK") == "Tamam"
        assert QCoreApplication.translate("QLineEdit", "&Paste") == "&Yapıştır"
    finally:
        app.removeTranslator(cevirmen)
    assert ceviri.qt_ceviri_yukle(app, "en") is None                    # English needs none
    assert QCoreApplication.translate("QPlatformTheme", "OK") == "OK"


def test_derleme_her_dilin_qt_cevirisini_tasir():
    import sys
    sys.path.insert(0, str(KOK.parent))
    from araclar import derle
    from pasteguard import ceviri
    dosyalar = derle.qt_cevirileri()
    assert sorted(d.name for d in dosyalar) == sorted(f"qtbase_{k}.qm" for k in ceviri.diller() if k != "en")
    assert all(d.is_file() for d in dosyalar)


def test_arayuz_dili_sayi_ve_fiyat_bicimi_arayuz_dilinde(tmp_path):
    """5.11: on English Windows a Turkish UI shows Turkish numbers and prices (1.0.3 showed "19.99"), and an
    English UI shows English ones; Qt's own texts follow too, the previous translator is removed."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QCoreApplication, QLocale
    from PySide6.QtWidgets import QApplication
    from pasteguard import ceviri, satis
    from pasteguard.arayuz.ayarlar_penceresi import AyarlarPenceresi
    from pasteguard.cekirdek.ayarlar import Ayarlar
    app = QApplication.instance() or QApplication([])
    QLocale.setDefault(QLocale("en_US"))                       # as on English Windows
    try:
        ceviri.arayuz_dili(app, "tr")
        assert QLocale().toString(satis.FIYAT, "f", 2) == "19,99" and QLocale().toString(1000000) == "1.000.000"
        assert QCoreApplication.translate("QPlatformTheme", "OK") == "Tamam"
        p = AyarlarPenceresi(Ayarlar(), tmp_path / "olaylar.jsonl", False)
        p.move(-4000, -4000)
        assert "19,99" in p._fiyat.text()
        p.close()
        ceviri.arayuz_dili(app, "en")
        assert QLocale().toString(satis.FIYAT, "f", 2) == "19.99"
        assert QCoreApplication.translate("QPlatformTheme", "OK") == "OK"
    finally:
        ceviri.arayuz_dili(app, "tr")
