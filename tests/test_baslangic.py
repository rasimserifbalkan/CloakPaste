"""Start-with-Windows command: from source and as the compiled exe (the exe case was broken: it
relied on sys.frozen, which Nuitka does not set)."""

from pathlib import Path

from pasteguard.sistem import baslangic, derleme


def test_kaynaktan_pythonw_ve_baslat():
    k = baslangic.komut()
    assert "pythonw.exe" in k and k.endswith('baslat.pyw"')


def test_derlenmis_exe_kendi_yolu(monkeypatch):
    exe = Path(r"C:\Users\u\AppData\Local\Programs\CloakPaste\CloakPaste.exe")
    monkeypatch.setattr(derleme, "derlenmis", lambda: True)
    monkeypatch.setattr(derleme, "exe_yolu", lambda: exe)
    assert baslangic.komut() == f'"{exe}"'
