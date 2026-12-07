"""Machine identity and the protected clock value (Windows registry)."""

import winreg

from .. import AD

_KRIPTO = r"SOFTWARE\Microsoft\Cryptography"
_SAAT = "Software\\Gelkansoft\\" + AD


class MakineHatasi(OSError):
    """MachineGuid could not be read: no activation, Pro stays off (protocol section 1)."""


def guid():
    """MachineGuid from the 64-bit view (a 32-bit process would otherwise read a redirected
    key). The raw value is only hashed (lisans.makine_ozeti), never sent or stored."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _KRIPTO, 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as a:
            deger, tur = winreg.QueryValueEx(a, "MachineGuid")
    except OSError as e:
        raise MakineHatasi(f"MachineGuid unreadable: {type(e).__name__}") from None
    if tur != winreg.REG_SZ or not deger.strip():
        raise MakineHatasi("MachineGuid empty")
    return deger


def son_zaman_oku():
    """Second copy of the latest clock value seen (the first is in the license file).
    Missing means 0: max() with the file copy decides."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _SAAT) as a:
            deger, tur = winreg.QueryValueEx(a, "SonZaman")
    except OSError:
        return 0
    return deger if tur == winreg.REG_QWORD else 0


def son_zaman_yaz(deger):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _SAAT) as a:
        winreg.SetValueEx(a, "SonZaman", 0, winreg.REG_QWORD, int(deger))
