"""Why Windows is closing us, read from a window message (proje-baslama-talimatlari.md 5.6).

- WM_ENDSESSION (wParam TRUE) with ENDSESSION_CLOSEAPP: Restart Manager, i.e. the installer or
  uninstaller closing the running program; without it: sign-out or shutdown. Sent to every
  top-level window, Qt's internal ones included; whichever gets it first, Qt quits right after.
- WM_CLOSE to our listener window: nobody can click it; it comes from "taskkill /IM" without /F,
  which is how the installer template asks first (koruma/kurulum/gelkansoft.iss, GkKapat).
"""

import ctypes
from ctypes import wintypes

WM_CLOSE = 0x0010
WM_ENDSESSION = 0x0016
ENDSESSION_CLOSEAPP = 0x00000001


def _msg(mesaj):
    """`mesaj`: address of a MSG, as Qt's nativeEvent / nativeEventFilter pass it."""
    return wintypes.MSG.from_address(int(mesaj))


def oturum_sonu(mesaj):
    """"kurulum" / "oturum_kapanisi" for a confirmed session end, else None."""
    msg = _msg(mesaj)
    if msg.message == WM_ENDSESSION and msg.wParam:
        return "kurulum" if msg.lParam & ENDSESSION_CLOSEAPP else "oturum_kapanisi"
    return None


def kapat_istegi(mesaj):
    return _msg(mesaj).message == WM_CLOSE


def mesaj_yap(kod, wparam=0, lparam=0):
    """A MSG for tests; keep the object alive while its address is used."""
    return wintypes.MSG(None, kod, wparam, lparam, 0, wintypes.POINT(0, 0))


def adres(msg):
    return ctypes.addressof(msg)
