"""Render the alert card and the settings pages in each theme to PNG files, off-screen,
for visual review. Events and settings come from a temporary folder, not the real ones.

    python araclar/kart_goruntusu.py <output dir>
"""

import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from pasteguard import ceviri
from pasteguard.arayuz.ayarlar_penceresi import AyarlarPenceresi
from pasteguard.arayuz.tema import stili_uygula
from pasteguard.cekirdek import olaylar
from pasteguard.cekirdek.ayarlar import Ayarlar
from pasteguard.lisans_istemcisi.lisans import Durum, Sonuc
from pasteguard.arayuz.uyari import UyariKarti
from pasteguard.cekirdek.maskele import maskele
from pasteguard.cekirdek.tespit import tespit

ORNEK = (
    "Merhaba, müşteri ahmet.yilmaz@firma.com.tr için ödeme alınamadı.\n"
    "Kart: 4111 1111 1111 1111, IBAN TR33 0006 1005 1978 6457 8413 26\n"
    "config: OPENAI_API_KEY=sk-proj-0123456789abcdefghijklmnopqrstuvwxyzABCD"
)


def main():
    cikti = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    cikti.mkdir(parents=True, exist_ok=True)
    uygulama = QApplication(sys.argv)
    ceviri.yukle(sys.argv[2] if len(sys.argv) > 2 else "tr")
    for tema in (Qt.ColorScheme.Light, Qt.ColorScheme.Dark):
        uygulama.styleHints().setColorScheme(tema)
        stili_uygula(uygulama)
        uygulama.processEvents()
        ad = "acik" if tema == Qt.ColorScheme.Light else "koyu"
        kart = UyariKarti()
        kart.move(-4000, -4000)
        bulgular = tespit(ORNEK)
        kart.uyar("ChatGPT", ORNEK, bulgular, maskele(ORNEK, bulgular)[0], True)
        kart._animasyon.stop()
        kart.setWindowOpacity(1)
        kart.move(-4000, -4000)
        uygulama.processEvents()
        kart.grab().save(str(cikti / f"uyari_{ad}.png"))
        kart.uyar("ChatGPT", ORNEK, bulgular, maskele(ORNEK, bulgular)[0], False, pro=False)
        kart._animasyon.stop()
        kart.setWindowOpacity(1)
        kart.move(-4000, -4000)
        uygulama.processEvents()
        kart.grab().save(str(cikti / f"uyari_ucretsiz_{ad}.png"))
        kart.maskelendi(4)
        kart.move(-4000, -4000)
        uygulama.processEvents()
        kart.grab().save(str(cikti / f"maskelendi_{ad}.png"))
        kart.close()
        _ayarlar(uygulama, cikti, ad)
    print("ok", cikti)


def _ayarlar(uygulama, cikti, ad):
    gecici = Path(tempfile.mkdtemp())
    simdi = datetime.now()
    for i, (olay, hedef, turler) in enumerate([
        ("uyari", "chatgpt", {"eposta": 2, "iban": 1}), ("maskele", "chatgpt", {"eposta": 2, "iban": 1}),
        ("uyari", "claude", {"api_anahtari": 1}), ("yoksay", "claude", {"api_anahtari": 1}),
        ("uyari", None, {"ozel": 3, "tckn": 1}), ("maskele", None, {"ozel": 3, "tckn": 1}),
        ("geri_coz", "chatgpt", {})]):
        olaylar.yaz(gecici / "olaylar.jsonl", olay, hedef, turler, zaman=simdi - timedelta(minutes=40 * (7 - i)))
    ayarlar = Ayarlar(kapali_turler=["eposta"], sozluk=["Acme Holding", "Proje Kartal", "db-prod-01"])
    pencere = AyarlarPenceresi(ayarlar, gecici / "olaylar.jsonl", False)
    pencere.resize(820, 600)
    pencere.move(-4000, -4000)
    pencere.show()
    pencere.lisans_goster(Sonuc(Durum.PRO, 0, bitis=int(time.time()) + 60 * 86400, koltuk=3), None)
    for i, sayfa in enumerate(("genel", "algilama", "sozluk", "olaylar", "lisans")):
        pencere.sayfa_goster(i)
        uygulama.processEvents()
        pencere.grab().save(str(cikti / f"ayarlar_{sayfa}_{ad}.png"))
    pencere.lisans_goster(Sonuc(Durum.UCRETSIZ, 0), ("lisans.mesaj.gecersiz", {}))
    pencere.sayfa_goster(2)
    uygulama.processEvents()
    pencere.grab().save(str(cikti / f"ayarlar_sozluk_ucretsiz_{ad}.png"))
    pencere.sayfa_goster(4)
    uygulama.processEvents()
    pencere.grab().save(str(cikti / f"ayarlar_lisans_ucretsiz_{ad}.png"))
    pencere.close()


if __name__ == "__main__":
    main()
