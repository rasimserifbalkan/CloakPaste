"""5.2: no lambda capturing a short-lived window hangs on a long-lived object's signal (license controller,
application, clipboard, tray). After opening and closing the windows, every long-lived signal has the same
number of receivers as before (Proofshot/CsvDrill had this pattern; CloakPaste's scan found none)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import SIGNAL, QCoreApplication, QEvent, QPoint  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pasteguard import ceviri  # noqa: E402
from pasteguard.arayuz import tepsi  # noqa: E402
from pasteguard.sistem.pencere import OnPlan  # noqa: E402


def _sayilar(app, d):
    return {
        "lisans.degisti": d._lisans.receivers(SIGNAL("degisti(PyObject,PyObject)")),
        "adres.geldi": d._adres.receivers(SIGNAL("geldi()")),
        "uygulama.aboutToQuit": app.receivers(SIGNAL("aboutToQuit()")),
        "pano.dataChanged": d._pano.receivers(SIGNAL("dataChanged()")),
        "tepsi.activated": d._tepsi.receivers(SIGNAL("activated(QSystemTrayIcon::ActivationReason)")),
    }


def test_pencere_ac_kapa_sonrasi_alici_sayisi_ayni(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ceviri.yukle("tr")
    monkeypatch.setattr(tepsi, "on_plan", lambda: OnPlan(r"C:\x\Code.exe", "x", 0))
    monkeypatch.setattr(tepsi.Denetci, "_ilk_acilis", lambda self: None)
    d = tepsi.Denetci(tmp_path)
    try:
        once = _sayilar(app, d)
        assert all(n >= 1 for n in once.values()), once         # the probe really sees the connections
        for _ in range(2):
            d._ayarlari_ac(0)
            d._pencere.move(-4000, -4000)
            d._pencere.close()
            d._pro_teklif("maskele", QPoint(-4000, -4000))
            d._balon.close()
            d.yardim_ac()
            d._yardim.move(-4000, -4000)
            d._yardim.close()
            for _ in range(5):
                app.processEvents()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        assert _sayilar(app, d) == once
    finally:
        d._adres.kapat()
