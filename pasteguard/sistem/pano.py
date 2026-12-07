"""Clipboard text via ctypes, for processes without Qt (the MCP server)."""

import ctypes
import time
from ctypes import wintypes

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# Handles are pointer-sized: without explicit types ctypes truncates them to 32 bits on x64.
_user32.OpenClipboard.argtypes = [wintypes.HWND]
_user32.OpenClipboard.restype = wintypes.BOOL
_user32.CloseClipboard.restype = wintypes.BOOL
_user32.EmptyClipboard.restype = wintypes.BOOL
_user32.GetClipboardData.argtypes = [wintypes.UINT]
_user32.GetClipboardData.restype = wintypes.HANDLE
_user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
_user32.SetClipboardData.restype = wintypes.HANDLE
_kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
_kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
_kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
_kernel32.GlobalLock.restype = wintypes.LPVOID
_kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
_kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
_kernel32.GlobalFree.restype = wintypes.HGLOBAL

_CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002


class PanoMesgul(OSError):
    """Another process holds the clipboard open."""


def _ac(deneme=10):
    for _ in range(deneme):
        if _user32.OpenClipboard(None):
            return
        time.sleep(0.05)
    raise PanoMesgul("clipboard is locked by another process")


def yaz(metin):
    """The clipboard is opened before any memory is allocated, so a busy clipboard leaks
    nothing. The block may hold a restored secret: on failure it is zeroed, then freed."""
    veri = ctypes.create_unicode_buffer(metin)  # UTF-16 with terminating NUL
    boyut = ctypes.sizeof(veri)
    _ac()
    tutamac = None
    try:
        tutamac = _kernel32.GlobalAlloc(_GMEM_MOVEABLE, boyut)
        if not tutamac:
            raise ctypes.WinError(ctypes.get_last_error())
        kilitli = _kernel32.GlobalLock(tutamac)
        if not kilitli:
            raise ctypes.WinError(ctypes.get_last_error())
        ctypes.memmove(kilitli, veri, boyut)
        _kernel32.GlobalUnlock(tutamac)
        _user32.EmptyClipboard()
        if not _user32.SetClipboardData(_CF_UNICODETEXT, tutamac):
            raise ctypes.WinError(ctypes.get_last_error())
        tutamac = None  # owned by the system from here on
    finally:
        if tutamac:
            kilitli = _kernel32.GlobalLock(tutamac)
            if kilitli:
                ctypes.memset(kilitli, 0, boyut)
                _kernel32.GlobalUnlock(tutamac)
            _kernel32.GlobalFree(tutamac)
        _user32.CloseClipboard()
        ctypes.memset(veri, 0, boyut)


def oku():
    """Clipboard text, or None when it holds no text."""
    _ac()
    try:
        tutamac = _user32.GetClipboardData(_CF_UNICODETEXT)
        if not tutamac:
            return None
        kilitli = _kernel32.GlobalLock(tutamac)
        if not kilitli:
            return None
        try:
            return ctypes.wstring_at(kilitli)
        finally:
            _kernel32.GlobalUnlock(tutamac)
    finally:
        _user32.CloseClipboard()
