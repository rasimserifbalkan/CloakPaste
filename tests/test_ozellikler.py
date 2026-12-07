"""O1, O3, Y3 (urunduzeltmeleri/pasteguard.md): one Pro table, one version, the buy link."""

import re
from pathlib import Path

from pasteguard import SURUM
from pasteguard.ozellikler import PRO_GEREKIR, Ozellik, acik_mi

KOK = Path(__file__).resolve().parent.parent


def test_tablo_eksiksiz_ve_readme_ile_ayni():
    assert set(PRO_GEREKIR) == set(Ozellik)
    pro = {o for o, gerek in PRO_GEREKIR.items() if gerek}
    assert pro == set()
    for o in Ozellik:
        assert acik_mi(o, True)
        assert acik_mi(o, False)


def test_kapilar_yalniz_tabloya_soruyor():
    """No gate keeps its own rule: Pro decisions go through acik_mi()."""
    for dosya in ("arayuz/tepsi.py", "arayuz/ayarlar_penceresi.py", "mcp_sunucu.py"):
        metin = (KOK / "pasteguard" / dosya).read_text(encoding="utf-8")
        assert "acik_mi(" in metin, dosya
        assert "_pro_gerekli" not in metin
    mcp = (KOK / "pasteguard" / "mcp_sunucu.py").read_text(encoding="utf-8")
    assert mcp.count("o.izinli(Ozellik.MCP)") == 8


def test_surum_tek_yerden():
    pyproject = (KOK / "pyproject.toml").read_text(encoding="utf-8")
    assert 'dynamic = ["version"]' in pyproject and 'attr = "pasteguard.SURUM"' in pyproject
    assert not re.search(r'^version\s*=\s*"', pyproject, re.M)   # no literal version string
    derle = (KOK / "araclar" / "derle.py").read_text(encoding="utf-8")
    assert "from pasteguard import AD, SURUM" in derle and not re.search(r'SURUM\s*=\s*"', derle)
    iss = (KOK / "araclar" / "kurulum.iss").read_text(encoding="utf-8")
    # version only from derle.py (/DSurum); AppId exactly as first written ([M], 8.3.5)
    assert "#define Surum" not in iss and '#define AppId "{{4CBC59B2-E1C2-4E3E-A172-46D3AA6FF511}"' in iss
    sablon = Path(r"D:\Projects\gelkansoft.com\koruma\kurulum\gelkansoft.iss")
    if sablon.exists():   # the shared template is copied unchanged
        assert (KOK / "araclar" / "gelkansoft.iss").read_bytes() == sablon.read_bytes()
    assert re.fullmatch(r"\d+\.\d+\.\d+", SURUM)


def test_pro_al_baglantisi():
    from pasteguard.baglantilar import adres
    assert adres("satin_al", "en") == "https://gelkansoft.com/cloakpaste/#surumler"
    assert adres("satin_al", "tr") == "https://gelkansoft.com/tr/cloakpaste/#surumler"
    assert adres("gizlilik", "en") == "https://gelkansoft.com/cloakpaste/privacy.html"
    assert adres("lisanslar", "tr") == "https://gelkansoft.com/tr/cloakpaste/lisanslar.html"
    assert "?" not in adres("satin_al") and "utm" not in adres("satin_al")   # no tracking parameter


def test_paket_denetimi_sizintiyi_yakalar(tmp_path):
    """8.5: a file left out on purpose that comes back into the dist stops the release."""
    import sys
    sys.path.insert(0, str(KOK))
    from araclar import derle
    (tmp_path / "PySide6" / "qt-plugins" / "platforms").mkdir(parents=True)
    (tmp_path / "PySide6" / "qt-plugins" / "platforms" / "qwindows.dll").write_bytes(b"x")
    (tmp_path / "CloakPaste.exe").write_bytes(b"x")
    assert derle.paket_denetimi(tmp_path) == []                      # what must stay is not flagged
    (tmp_path / "qt6pdf.dll").write_bytes(b"x")
    (tmp_path / "PySide6" / "qt-plugins" / "imageformats").mkdir()
    (tmp_path / "PySide6" / "qt-plugins" / "imageformats" / "qsvg.dll").write_bytes(b"x")
    (tmp_path / "pythoncom314.dll").write_bytes(b"x")
    assert derle.paket_denetimi(tmp_path) == ["PySide6/qt-plugins/imageformats/qsvg.dll", "pythoncom314.dll", "qt6pdf.dll"]
    assert set(derle.DISLANAN_DLL) <= set(derle.PAKET_DISI)
    (tmp_path / "numpy.libs").mkdir()
    (tmp_path / "numpy.libs" / "libscipy_openblas.dll").write_bytes(b"x")
    assert "numpy.libs/libscipy_openblas.dll" in derle.paket_denetimi(tmp_path)


def test_ust_duzey_izin_listesi_beklenmeyeni_yakalar(tmp_path):
    """8.5: a top-level entry that is not in araclar/paket_listesi.txt (drift in the shared Python) stops the
    release, and so does a listed entry that is gone; case is ignored."""
    import fnmatch
    import sys
    sys.path.insert(0, str(KOK))
    from araclar import derle
    liste = tmp_path / "liste.txt"
    liste.write_text("# comment\nCloakPaste.exe\nPySide6/\nqt6core.dll\n", encoding="utf-8")
    dist = tmp_path / "dist"
    (dist / "PySide6").mkdir(parents=True)
    (dist / "CloakPaste.exe").write_bytes(b"x")
    (dist / "Qt6Core.dll").write_bytes(b"x")
    assert derle.ust_duzey_denetimi(dist, liste) == ([], [])
    (dist / "numpy").mkdir()
    (dist / "qt6core.dll").unlink()
    assert derle.ust_duzey_denetimi(dist, liste) == (["numpy/"], ["qt6core.dll"])
    # the real list: the product's own entries are in it, nothing kept out on purpose is
    gercek = {s.strip() for s in derle.PAKET_LISTESI.read_text(encoding="utf-8").splitlines()
              if s.strip() and not s.startswith("#")}
    assert {"CloakPaste.exe", "pasteguard/", "PySide6/"} <= gercek
    assert not {"numpy/", "numpy.libs/"} & gercek
    assert not [g for g in gercek for d in derle.PAKET_DISI if "/" not in d and fnmatch.fnmatch(g.lower(), d)]
