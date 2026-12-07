"""Browser address bar via UI Automation (comtypes).

The address bar is the first Edit control under the browser window: toolbar elements come
before the page in UIA's pre-order walk, so FindFirst stops early (measured in Chrome:
first call 115 ms, then 15-17 ms). Must be created and used on one thread, which has COM
initialised; the caller runs it off the UI thread because a hung browser blocks the call.
"""

import atexit

import comtypes
import comtypes.gen

from ..yollar import veri_dizini

# comtypes initialises COM on the thread that imports it (our worker) and registers CoUninitialize
# for interpreter exit, which runs on the MAIN thread, whose COM/OLE belongs to Qt. That unbalanced
# call crashed every exit with the UIA reader loaded (0xC0000005: 3/3 measured, 3/3 clean without
# it; installed 1.0.2 stayed hung in error reporting). The worker ends its own apartment (com_bitir).
atexit.unregister(comtypes._shutdown)
_baslatma = 1   # CoInitializeEx calls on this thread still to be matched; comtypes' import is the first

# comtypes picks a folder for generated wrappers when comtypes.client is imported: the first entry
# of comtypes.gen.__path__ if writeable, else it CREATES %APPDATA%\Python\Python3xx\comtypes_cache.
# In the release exe comtypes.gen is compiled in (no folder on disk), so it fell back to that
# folder outside the product and logged its path, the user name included (5.6 [M]). The product's
# own data folder comes first instead; the installer removes it on uninstall (araclar/kurulum.iss).
ONBELLEK = veri_dizini() / "comtypes_cache"
ONBELLEK.mkdir(parents=True, exist_ok=True)
comtypes.gen.__path__ = [str(ONBELLEK), *comtypes.gen.__path__]

import comtypes.client  # noqa: E402  (after the cache folder is set)

# _find_gen_dir tests __path__[0] for writing but returns __path__[-1]; the folder it should write
# to is set explicitly (comtypes' own switch for this).
comtypes.client.gen_dir = str(ONBELLEK)

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen import UIAutomationClient as UIA  # noqa: E402  (generated at runtime above)


class AdresOkuyucu:
    def __init__(self):
        self._uia = comtypes.client.CreateObject(UIA.CUIAutomation, interface=UIA.IUIAutomation)
        self._edit = self._uia.CreatePropertyCondition(UIA.UIA_ControlTypePropertyId, UIA.UIA_EditControlTypeId)

    def oku(self, hwnd):
        """Address bar text, or None when the window has no readable edit box."""
        pencere = self._uia.ElementFromHandle(hwnd)
        kutu = pencere.FindFirst(UIA.TreeScope_Descendants, self._edit)
        if not kutu:
            return None
        desen = kutu.GetCurrentPattern(UIA.UIA_ValuePatternId)
        if not desen:
            return None
        return desen.QueryInterface(UIA.IUIAutomationValuePattern).CurrentValue


_RPC_E_CHANGED_MODE = 0x80010106


def com_baslat():
    """Call once on the worker thread before creating AdresOkuyucu. comtypes already
    initialises the thread that imports it as STA, so the same mode is requested here (a
    thread that did not import comtypes still needs it); "already initialised in another
    mode" means COM is usable on this thread."""
    global _baslatma
    try:
        comtypes.CoInitializeEx(comtypes.COINIT_APARTMENTTHREADED)
    except OSError as e:
        if (e.winerror or 0) & 0xFFFFFFFF != _RPC_E_CHANGED_MODE:
            raise
        return   # failed: nothing to match
    _baslatma += 1


def com_bitir():
    """On the worker thread, after every UIA object is released: one CoUninitialize per
    CoInitializeEx on this thread (comtypes' own exit hook is off, see above)."""
    global _baslatma
    while _baslatma > 0:
        comtypes.CoUninitialize()
        _baslatma -= 1
