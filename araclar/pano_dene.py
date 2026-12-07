"""Put a known FAKE sample on the clipboard for manual testing.

    python araclar/pano_dene.py            # mixed sample
    python araclar/pano_dene.py temiz      # text without findings
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtGui import QGuiApplication

ORNEKLER = {
    "karisik": (
        "Merhaba, müşteri ahmet.yilmaz@firma.com.tr için ödeme alınamadı.\n"
        "Kart: 4111 1111 1111 1111, IBAN TR33 0006 1005 1978 6457 8413 26, TCKN 10000000146\n"
        "config: OPENAI_API_KEY=sk-proj-" + "0123456789abcdefghijklmnopqrstuvwxyzABCD"
    ),
    "temiz": "Bu metinde hassas veri yok. Sipariş no 1234567890123456, tel 05321234567.",
}


def main():
    ad = sys.argv[1] if len(sys.argv) > 1 else "karisik"
    uygulama = QGuiApplication(sys.argv)
    uygulama.clipboard().setText(ORNEKLER[ad])
    uygulama.processEvents()
    print("panoya kondu:", ad)
    # Qt flushes the clipboard on exit (OleFlushClipboard), so the text stays after we quit.


if __name__ == "__main__":
    main()
