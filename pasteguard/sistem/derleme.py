"""Is this the compiled release, and where is its exe."""

import ctypes
from ctypes import wintypes
from pathlib import Path

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
_kernel32.GetModuleFileNameW.restype = wintypes.DWORD


def derlenmis():
    """Nuitka defines __compiled__ in every module it compiles; running from source it is
    absent (development: the integrity check is skipped and Pro is on)."""
    return "__compiled__" in globals()


def exe_yolu():
    """The running process's own exe, from Windows. Not sys.executable: Nuitka standalone
    points that at a python.exe path inside the dist folder that does not exist (measured on
    the first trial build: FileNotFoundError, integrity failed)."""
    boy = 32768
    tampon = ctypes.create_unicode_buffer(boy)
    n = _kernel32.GetModuleFileNameW(None, tampon, boy)
    if n == 0 or n >= boy:
        raise ctypes.WinError(ctypes.get_last_error())
    return Path(tampon.value)
