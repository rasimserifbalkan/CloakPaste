"""The installer's THIRD-PARTY-LICENSES.md carries the full license texts (8.3.2): LGPL v3 and the
GPL v3 it incorporates, every bundled distribution's own license file, no draft marks."""

from araclar import ucuncu_taraf


def test_lisans_metinleri_tam(tmp_path):
    metin = ucuncu_taraf.uret(tmp_path / "L.md").read_text(encoding="utf-8")
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in metin and "GNU GENERAL PUBLIC LICENSE" in metin
    assert "Fluent UI System Icons" in metin and "PSF" in metin
    for ad in ("comtypes", "mcp", "cryptography", "Nuitka"):
        assert f"## {ad} " in metin, ad
    assert "{{" not in metin and "DRAFT" not in metin


def test_python_openssl_satiri_derleyen_pythonla_ayni(tmp_path):
    """4.3: the OpenSSL that Python's ssl module puts in the package is listed with the version of the Python
    that builds it (read from ssl.OPENSSL_VERSION text by the shared generator), in the site table and in the
    installer's THIRD-PARTY-LICENSES; the Qt components block is there too."""
    import re
    from araclar.lisans.ucuncu_taraf import openssl_surumu
    surum = openssl_surumu()
    tablo = ucuncu_taraf.TABLO.read_text(encoding="utf-8")
    satir = next(s for s in tablo.splitlines() if s.startswith("| OpenSSL"))
    assert f"| OpenSSL {surum} (comes with Python's ssl module: libssl-3.dll, libcrypto-3.dll) | {surum} | Apache-2.0 |" in satir
    metin = ucuncu_taraf.uret(tmp_path / "L.md").read_text(encoding="utf-8")
    assert f"## OpenSSL {surum}" in metin
    assert re.search(r"^## Qt 6\.\d+\.\d+ third-party components", metin, re.M)


def test_nuitka_satiri_agpl_istisnasi(tmp_path):
    """4.3: Nuitka 4.x is AGPL-3.0 with the Nuitka Runtime Library Exception 1.0; "Apache-2.0" was wrong."""
    tablo = ucuncu_taraf.TABLO.read_text(encoding="utf-8")
    satir = next(s for s in tablo.splitlines() if s.startswith("| Nuitka"))
    assert "| AGPL-3.0 with the Nuitka Runtime Library Exception 1.0 |" in satir and "Apache" not in satir
    metin = ucuncu_taraf.uret(tmp_path / "L.md").read_text(encoding="utf-8")
    assert "## Nuitka" in metin and "Runtime Library Exception" in metin
