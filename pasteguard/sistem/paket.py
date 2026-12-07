"""Running from the Microsoft Store package (MSIX) or not.

The Store build is the same exe inside an MSIX package. There some things work differently and are
measured, not assumed (tasks/todo.md, Microsoft Store): the HKCU Run value is not used (the package
declares a StartupTask, switched on in Windows Settings), and writes to %LOCALAPPDATA% land in the
package's own folder, removed with the app.
"""

import ctypes
import os
import winreg
from ctypes import wintypes
from pathlib import Path

_APPMODEL_ERROR_NO_PACKAGE = 15700
_ERROR_INSUFFICIENT_BUFFER = 122
# The site installer's AppId (araclar/kurulum.iss, never changes; tests/test_ozellikler.py ties the two).
# A per-user Inno Setup install registers HKCU\...\Uninstall\<AppId>_is1.
SITE_APPID = "{4CBC59B2-E1C2-4E3E-A172-46D3AA6FF511}"
_SITE_KAYDI = r"Software\Microsoft\Windows\CurrentVersion\Uninstall" + "\\" + SITE_APPID + "_is1"


def aile_adi():
    """Package family name ("GelkanSoft.CloakPaste_795sycc9y81sr") or None outside a package."""
    uzunluk = wintypes.UINT(0)
    kod = ctypes.windll.kernel32.GetCurrentPackageFamilyName(ctypes.byref(uzunluk), None)
    if kod == _APPMODEL_ERROR_NO_PACKAGE:
        return None
    if kod != _ERROR_INSUFFICIENT_BUFFER:
        raise OSError(kod, "GetCurrentPackageFamilyName")
    tampon = ctypes.create_unicode_buffer(uzunluk.value)
    kod = ctypes.windll.kernel32.GetCurrentPackageFamilyName(ctypes.byref(uzunluk), tampon)
    if kod:
        raise OSError(kod, "GetCurrentPackageFamilyName")
    return tampon.value


def paketli():
    return aile_adi() is not None


def disaridan_yol(yol):
    """The path a program outside the package (Explorer) must open for `yol`.

    Measured 2026-10-01 (Windows 10 19044, packaged copy): a folder the app creates under
    %LOCALAPPDATA% lands in Packages\\<family>\\LocalCache\\Local\\..., invisible outside; a folder that
    already existed outside the package (the site build's data folder) is written in place."""
    aile = aile_adi()
    if aile is None:
        return yol
    yerel = Path(os.environ.get("LOCALAPPDATA", ""))
    try:
        goreli = Path(yol).relative_to(yerel)
    except ValueError:
        return yol
    ozel = yerel / "Packages" / aile / "LocalCache" / "Local" / goreli
    return ozel if ozel.exists() else Path(yol)


def site_surumu_kurulu():
    """The site download (Inno Setup) is installed for this user. Read only: the Store build tells
    the user once and never removes or changes that installation."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _SITE_KAYDI):
            return True
    except FileNotFoundError:
        return False
