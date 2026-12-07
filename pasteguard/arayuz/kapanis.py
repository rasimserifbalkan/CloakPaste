"""Hearing Windows ask the program to close, so the exit leaves its reason in the log (5.6 [M]).

- Session end / Restart Manager (WM_ENDSESSION) reaches every top-level window, Qt's internal ones
  first; Qt quits after the first, so an application-wide filter logs it, not one window.
- "taskkill /IM" without /F (the installer's polite close) sends WM_CLOSE only to *visible*
  windows (measured 2026-09-30: a hidden window got nothing, taskkill still said SUCCESS, the
  template then ends the process with /F and no trace), and only to one: the process's first in
  z-order. So the listener is a visible but empty tool window kept on top: fully transparent, 1x1
  and off-screen, no taskbar or Alt+Tab entry, never activated (with the settings window in front,
  a plain tool window lost the message). Nobody can click it, so a WM_CLOSE on it is the
  installer's request.
"""

from PySide6.QtCore import QAbstractNativeEventFilter, Qt
from PySide6.QtWidgets import QApplication, QWidget

from .. import AD, gunluk
from ..sistem.oturum import kapat_istegi, oturum_sonu


class OturumSuzgeci(QAbstractNativeEventFilter):
    def nativeEventFilter(self, tur, mesaj):
        sebep = oturum_sonu(mesaj)
        if sebep is not None:
            gunluk.cikis(sebep)   # Qt quits by itself; Windows ends the process right after
        return False, 0


class KapanisDinleyici(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle(AD)
        self.setWindowOpacity(0.0)
        self.setGeometry(-32000, -32000, 1, 1)

    def nativeEvent(self, tur, mesaj):
        if kapat_istegi(mesaj):
            gunluk.cikis("kurulum")
            QApplication.quit()
            return True, 0
        return False, 0


def kur(uygulama):
    """Call once after the QApplication exists; keep the returned pair alive until exec() returns."""
    suzgec = OturumSuzgeci()
    uygulama.installNativeEventFilter(suzgec)
    dinleyici = KapanisDinleyici()
    dinleyici.show()
    return suzgec, dinleyici
