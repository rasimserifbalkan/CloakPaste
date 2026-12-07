"""PasteGuard-side (not shared) license helpers: MachineGuid and the registry clock value."""

import winreg

from pasteguard.sistem import makine


def test_makine_guid_okunur():
    assert len(makine.guid().strip()) >= 32


def test_son_zaman_kayit_defteri(monkeypatch):
    anahtar = r"Software\Gelkansoft\PasteGuardTest"
    monkeypatch.setattr(makine, "_SAAT", anahtar)
    try:   # a run killed half-way may have left the test key behind
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, anahtar)
    except FileNotFoundError:
        pass
    try:
        assert makine.son_zaman_oku() == 0
        makine.son_zaman_yaz(1_790_000_000)
        assert makine.son_zaman_oku() == 1_790_000_000
    finally:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, anahtar)
        except FileNotFoundError:
            pass
