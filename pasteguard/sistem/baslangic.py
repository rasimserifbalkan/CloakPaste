"""Start with Windows: a value under HKCU Run. Written only when the user switches it on, or by the
installer's optional "Start with Windows" task (araclar/kurulum.iss writes the same value, so the
Settings switch shows the right state either way)."""

import sys
import winreg
from pathlib import Path

from .. import AD
from . import derleme

_ANAHTAR = r"Software\Microsoft\Windows\CurrentVersion\Run"
_AD = AD   # HKCU Run value name; the installer writes the same


def komut():
    """Compiled: the program's own exe (not sys.executable: Nuitka points that at a python.exe
    inside the dist folder, and sets no sys.frozen). From source: pythonw running baslat.pyw."""
    if derleme.derlenmis():
        return f'"{derleme.exe_yolu()}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    betik = Path(__file__).resolve().parents[2] / "baslat.pyw"
    return f'"{pythonw}" "{betik}"'


def acik_mi():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _ANAHTAR) as a:
            deger, _ = winreg.QueryValueEx(a, _AD)
    except FileNotFoundError:
        return False
    return deger.lower() == komut().lower()   # the installer may write the path in another case


def ayarla(acik):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _ANAHTAR, 0, winreg.KEY_SET_VALUE) as a:
        if acik:
            winreg.SetValueEx(a, _AD, 0, winreg.REG_SZ, komut())
        else:
            try:
                winreg.DeleteValue(a, _AD)
            except FileNotFoundError:
                pass  # already off: the requested state holds
