"""License-flow screenshots (P7) from real windows on screen, TR/EN x light/dark:

    python araclar/lisans_goruntusu.py [output dir]   # default: site-bilgileri/gorseller/lisans

States shown are the ones the program really reaches (lisans.Durum + the messages the license
controller publishes); no key or machine data appears. Same capture method as
site_goruntusu.py: the window's own pixels (grab()), never a screen region.
"""

import os
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("QT_SCALE_FACTOR", "1.5")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pasteguard import ceviri  # noqa: E402
from pasteguard.arayuz.ayarlar_penceresi import LISANS_SAYFASI, AyarlarPenceresi  # noqa: E402
from pasteguard.arayuz.pro_balonu import ProBalonu  # noqa: E402
from pasteguard.arayuz.tema import tercih_uygula  # noqa: E402
from pasteguard.cekirdek.ayarlar import Ayarlar  # noqa: E402
from pasteguard.lisans_istemcisi.lisans import Durum, Sonuc  # noqa: E402

GUN = 86400


def durumlar():
    """(file name, Sonuc, message or None, devices in use or None, Pro?)"""
    simdi = int(datetime.now().timestamp())
    return [
        ("01-ucretsiz", Sonuc(Durum.UCRETSIZ, 0), None, None),
        ("02-bekliyor", Sonuc(Durum.BEKLIYOR, 0), ("lisans.mesaj.ulasilamadi", {}), None),
        ("03-etkinlesti", Sonuc(Durum.PRO, 0, bitis=simdi + 60 * GUN, koltuk=3),
         ("lisans.mesaj.etkinlesti", {"kullanilan": 1, "koltuk": 3}), 1),
        ("04-pro", Sonuc(Durum.PRO, 0, bitis=simdi + 41 * GUN, koltuk=3), None, 2),
        ("05-koltuk-dolu", Sonuc(Durum.BEKLIYOR, 0), ("lisans.mesaj.koltuk_dolu", {"kullanilan": 3, "koltuk": 3}), None),
        ("06-suresi-doldu", Sonuc(Durum.SURESI_DOLDU, 0, bitis=simdi - 2 * GUN, koltuk=3), None, None),
        ("07-iade", Sonuc(Durum.REDDEDILDI, 0), ("lisans.red.iade", {}), None),
        ("08-anahtar-yanlis", Sonuc(Durum.UCRETSIZ, 0), ("lisans.mesaj.gecersiz", {}), None),
    ]


def bekle(uygulama, saniye=0.6):
    son = time.time() + saniye
    while time.time() < son:
        uygulama.processEvents()
        time.sleep(0.02)


def main():
    cikti = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        Path(__file__).resolve().parent.parent / "site-bilgileri" / "gorseller" / "lisans"
    cikti.mkdir(parents=True, exist_ok=True)
    uygulama = QApplication(sys.argv)
    ekran = QGuiApplication.primaryScreen().availableGeometry()
    for dil in ("tr", "en"):
        ceviri.arayuz_dili(uygulama, dil)   # as the product applies it (texts, 19,99 / 19.99, Qt texts)
        for tema, ad in (("acik", "light"), ("koyu", "dark")):
            tercih_uygula(uygulama, tema)
            uygulama.processEvents()
            pencere = AyarlarPenceresi(Ayarlar(), Path(os.environ.get("TEMP", ".")) / "pg-yok.jsonl", False)
            pencere.resize(900, 620)
            pencere.move(ekran.center() - pencere.rect().center())
            pencere.sayfa_goster(LISANS_SAYFASI)
            pencere.show()
            for dosya, sonuc, mesaj, kullanilan in durumlar():
                pencere.lisans_goster(sonuc, mesaj, kullanilan)
                bekle(uygulama)
                pencere.grab().save(str(cikti / f"{dosya}-{dil}-{ad}.png"))
            # the Pro popover a Free user sees after clicking a locked feature (5.16.2)
            pencere.lisans_goster(Sonuc(Durum.UCRETSIZ, 0), None, None)
            balon = ProBalonu("maskele")
            balon.goster(pencere.mapToGlobal(QPoint(380, 200)))
            bekle(uygulama)
            balon.grab().save(str(cikti / f"09-pro-balonu-{dil}-{ad}.png"))
            balon.close()
            pencere.close()
    print(f"{len(list(cikti.glob('*.png')))} PNG -> {cikti}")


if __name__ == "__main__":
    main()
