"""Win32 via ctypes: foreground window and clipboard history setting. Windows only."""

import ctypes
import winreg
from ctypes import wintypes
from typing import NamedTuple

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_kernel32.OpenProcess.restype = wintypes.HANDLE
_kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def _surec_yolu(pid):
    """Empty string when the process cannot be opened (e.g. elevated, we are not)."""
    tutamac = _kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not tutamac:
        return ""
    try:
        boy = wintypes.DWORD(1024)
        tampon = ctypes.create_unicode_buffer(boy.value)
        if not _kernel32.QueryFullProcessImageNameW(tutamac, 0, tampon, ctypes.byref(boy)):
            return ""
        return tampon.value
    finally:
        _kernel32.CloseHandle(tutamac)


class OnPlan(NamedTuple):
    yol: str      # executable path; "" if the process cannot be opened
    baslik: str
    hwnd: int     # 0 when there is no foreground window


def on_plan():
    """Foreground window: executable path, title and handle."""
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return OnPlan("", "", 0)
    uzunluk = _user32.GetWindowTextLengthW(hwnd)
    tampon = ctypes.create_unicode_buffer(uzunluk + 1)
    _user32.GetWindowTextW(hwnd, tampon, uzunluk + 1)
    pid = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return OnPlan(_surec_yolu(pid.value), tampon.value, hwnd)


def pano_gecmisi_acik():
    """Windows clipboard history (Win+V). Missing value means the user never enabled it."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Clipboard") as anahtar:
            deger, _ = winreg.QueryValueEx(anahtar, "EnableClipboardHistory")
    except FileNotFoundError:
        return False
    return deger == 1


def gorev_cubugu_koyu_mu():
    """Taskbar (not app) theme: the tray icon sits on the taskbar. Missing value = dark (the
    Windows 10 default for the system/taskbar colour)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as anahtar:
            deger, _ = winreg.QueryValueEx(anahtar, "SystemUsesLightTheme")
    except FileNotFoundError:
        return True
    return deger == 0


_SPI_GETCLIENTAREAANIMATION = 0x1042


def animasyonlar_acik():
    """Windows "Animation effects" (proje-baslama-talimatlari.md 5.15.2): when the user turned it off,
    the app shows changes at once. Unreadable -> animations on (Windows' default)."""
    deger = wintypes.BOOL(True)
    if not _user32.SystemParametersInfoW(_SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(deger), 0):
        return True
    return bool(deger.value)


_ASFW_ANY = -1


def one_gecmeye_izin_ver():
    """A second start (or an activation link) hands over to the running copy, which is in the
    background: Windows only lets it take the foreground if the process the user just started allows
    it. Failure is harmless (the window then flashes in the taskbar instead)."""
    _user32.AllowSetForegroundWindow(_ASFW_ANY)
