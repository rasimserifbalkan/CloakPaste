"""Site screenshots from the real app windows, on screen (proje-baslama-talimatlari.md 10.1, 5.16.10).

    python araclar/site_goruntusu.py [output dir]      # default: site-bilgileri/gorseller/sayfalar

Every main screen x TR/EN x light/dark, plus MANIFEST.md. The windows open on the screen for a
moment (real Windows platform, 1.5x scale) and are captured with QWidget.grab(): only the window's
own pixels, never whatever is behind it on the desktop, no retouching, never offscreen. Sample data is
fake but realistic in form (reserved .test domains, the well-known 4111... test card, example IBANs,
keys spelled EXAMPLE); nothing personal, no machine name. The clipboard is not touched here (the
real-use shots are araclar/vitrin_goruntusu.py).
"""

import os
import platform
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_SCALE_FACTOR", "1.5")   # 2 would not fit a 1080p screen (window gets clamped)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pasteguard import AD, SURUM, ceviri  # noqa: E402
from pasteguard.arayuz.ayarlar_penceresi import LISANS_SAYFASI, AyarlarPenceresi  # noqa: E402
from pasteguard.arayuz.hakkinda import HakkindaPenceresi  # noqa: E402
from pasteguard.arayuz.pro_balonu import ProBalonu  # noqa: E402
from pasteguard.arayuz.tanitim import TanitimPenceresi  # noqa: E402
from pasteguard.arayuz.tema import tercih_uygula  # noqa: E402
from pasteguard.arayuz.uyari import UyariKarti  # noqa: E402
from pasteguard.arayuz.yardim import YardimPenceresi  # noqa: E402
from pasteguard.cekirdek import olaylar  # noqa: E402
from pasteguard.cekirdek.ayarlar import Ayarlar  # noqa: E402
from pasteguard.cekirdek.maskele import maskele  # noqa: E402
from pasteguard.cekirdek.tespit import tespit  # noqa: E402
from pasteguard.lisans_istemcisi.lisans import Durum, Sonuc  # noqa: E402

ANAHTAR_ORNEGI = "sk-ant-api03-" + "EXAMPLE0" * 11 + "-EXAMPLEAA"   # spelled EXAMPLE: plainly not a real key
ORNEK = {
    "tr": ("Merhaba, müşteri ayse.yilmaz@ornek-firma.test için ödeme alınamadı.\n"
           "Kart: 4111 1111 1111 1111, IBAN TR33 0006 1005 1978 6457 8413 26\n"
           "config: ANTHROPIC_API_KEY=" + ANAHTAR_ORNEGI),
    "en": ("Hi, the payment for customer jane.doe@acme.test failed.\n"
           "Card: 4111 1111 1111 1111, IBAN DE89 3704 0044 0532 0130 00\n"
           "config: ANTHROPIC_API_KEY=" + ANAHTAR_ORNEGI),
}
SOZLUK = {"tr": ["Acme Holding", "Proje Kartal", "db-prod-01"], "en": ["Acme Corp", "Project Falcon", "db-prod-01"]}

# (file stem, what it shows) - also the MANIFEST rows
EKRANLAR = [
    ("01-uyari", "Alert card: sensitive data on the clipboard while switching to an AI chat (Pro: Mask button)"),
    ("02-maskelendi", "Alert card after masking (placeholders on the clipboard, Undo)"),
    ("03-genel", "Main window, General page (Pro state)"),
    ("04-algilama", "Main window, Detection page: every data type with a switch"),
    ("05-ozel-sozluk", "Main window, Custom terms page (Pro)"),
    ("06-olaylar", "Main window, Activity page (Pro): 7-day summary, recent events, no values stored"),
    ("07-pro", "Main window, Pro page in the free edition: table from ozellikler.py, price, Get Pro, I already have a key"),
    ("07b-pro-fiyat", "Same Pro page scrolled down: price line (one-time, 3 computers, 1.x updates), Get Pro, refund sentence"),
    ("08-lisans", "Main window, License page with Pro active (valid until, devices in use)"),
    ("09-pro-balonu", "Free edition: popover after clicking a locked feature (5.16.2)"),
    ("10-yardim", "Built-in user guide (F1), topic: the alert card"),
    ("11-hakkinda", "About"),
    ("12-tanitim", "First start, step 1 of 3 (skippable)"),
]


def goster_ve_cek(uygulama, pencere, dosya):
    ekran = QGuiApplication.primaryScreen().availableGeometry()
    pencere.move(ekran.center() - pencere.rect().center())
    pencere.show()
    pencere.raise_()
    son = time.time() + 0.6
    while time.time() < son:
        uygulama.processEvents()
        time.sleep(0.02)
    pencere.grab().save(str(dosya))
    pencere.hide()


def manifest(cikti):
    satirlar = [
        f"# {AD} — site screenshots (sayfalar)", "",
        f"Taken {datetime.now():%Y-%m-%d} with `python araclar/site_goruntusu.py` from {AD} {SURUM} (source), "
        f"Windows {platform.release()} build {sys.getwindowsversion().build}, scale 1.5x. Real windows on screen, "
        "captured with `QWidget.grab()` (window pixels only, no desktop), no retouching, not offscreen. "
        "Sample values are fake (.test domains, the 4111… test card, example IBANs, keys spelled EXAMPLE).",
        "", "Files: `<screen>-<tr|en>-<light|dark>.png`.", "",
        "| Screen | Shows |", "|---|---|",
    ] + [f"| `{ad}` | {aciklama} |" for ad, aciklama in EKRANLAR] + [
        "", "Windows 11 shots are missing (development machine is Windows 10); take them with the same script on "
        "Windows 11 (proje-baslama-talimatlari.md 5.15.1).",
    ]
    (cikti / "MANIFEST.md").write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def main():
    cikti = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        Path(__file__).resolve().parent.parent / "site-bilgileri" / "gorseller" / "sayfalar"
    cikti.mkdir(parents=True, exist_ok=True)
    uygulama = QApplication(sys.argv)
    veri = Path(tempfile.mkdtemp())
    simdi = datetime.now()
    for i, (olay, hedef, turler) in enumerate([
            ("uyari", "chatgpt", {"eposta": 2, "iban": 1}), ("maskele", "chatgpt", {"eposta": 2, "iban": 1}),
            ("uyari", "claude", {"api_anahtari": 1}), ("maskele", "claude", {"api_anahtari": 1}),
            ("uyari", "gemini", {"ozel": 2, "kredi_karti": 1}), ("maskele", "gemini", {"ozel": 2, "kredi_karti": 1}),
            ("geri_coz", "chatgpt", {})]):
        olaylar.yaz(veri / "olaylar.jsonl", olay, hedef, turler, zaman=simdi - timedelta(minutes=37 * (7 - i)))
    pro = Sonuc(Durum.PRO, 0, bitis=int(simdi.timestamp()) + 58 * 86400, koltuk=3)
    for dil in ("tr", "en"):
        ceviri.arayuz_dili(uygulama, dil)   # as the product applies it (texts, 19,99 / 19.99, Qt texts)
        for tema in (Qt.ColorScheme.Light, Qt.ColorScheme.Dark):
            tercih_uygula(uygulama, "acik" if tema == Qt.ColorScheme.Light else "koyu")
            uygulama.processEvents()
            ad = "light" if tema == Qt.ColorScheme.Light else "dark"

            def yol(stem):
                return cikti / f"{stem}-{dil}-{ad}.png"

            metin = ORNEK[dil]
            bulgular = tespit(metin)
            kart = UyariKarti()
            kart.uyar("ChatGPT", metin, bulgular, maskele(metin, bulgular)[0], False)
            kart._animasyon.stop()
            kart.setWindowOpacity(1)
            goster_ve_cek(uygulama, kart, yol("01-uyari"))
            kart.maskelendi(len({metin[b.bas:b.son] for b in bulgular}))
            goster_ve_cek(uygulama, kart, yol("02-maskelendi"))
            kart.close()

            pencere = AyarlarPenceresi(Ayarlar(sozluk=SOZLUK[dil]), veri / "olaylar.jsonl", False)
            pencere.resize(900, 620)
            pencere.lisans_goster(pro, None, 2)
            for sayfa, stem in ((0, "03-genel"), (1, "04-algilama"), (2, "05-ozel-sozluk"), (3, "06-olaylar"),
                                (LISANS_SAYFASI, "08-lisans")):
                pencere.sayfa_goster(sayfa)
                goster_ve_cek(uygulama, pencere, yol(stem))
            pencere.lisans_goster(Sonuc(Durum.UCRETSIZ, 0), None, None)
            pencere.sayfa_goster(LISANS_SAYFASI)
            goster_ve_cek(uygulama, pencere, yol("07-pro"))
            kaydirma = pencere._lisans_sayfa.verticalScrollBar()   # lower half: price line, Get Pro, refund
            kaydirma.setValue(kaydirma.maximum())
            goster_ve_cek(uygulama, pencere, yol("07b-pro-fiyat"))
            kaydirma.setValue(0)
            pencere.show()
            balon = ProBalonu("maskele")
            balon.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)   # a popup closes on focus loss
            balon.goster(pencere.mapToGlobal(QPoint(380, 200)))
            son = time.time() + 0.6
            while time.time() < son:
                uygulama.processEvents()
                time.sleep(0.02)
            balon.grab().save(str(yol("09-pro-balonu")))
            balon.close()
            pencere.close()

            yardim = YardimPenceresi()
            yardim.konu_ac("02-uyari-ve-maskeleme")
            goster_ve_cek(uygulama, yardim, yol("10-yardim"))
            yardim.close()
            hakkinda = HakkindaPenceresi(ceviri.D("lisans.durum.pro"), veri)
            goster_ve_cek(uygulama, hakkinda, yol("11-hakkinda"))
            hakkinda.close()
            tanitim = TanitimPenceresi()
            goster_ve_cek(uygulama, tanitim, yol("12-tanitim"))
            tanitim.close()
    manifest(cikti)
    print(f"{len(list(cikti.glob('*.png')))} PNG + MANIFEST.md -> {cikti}")


if __name__ == "__main__":
    main()
