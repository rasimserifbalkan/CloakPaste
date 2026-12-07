"""The product's input to the shared third-party license generator (araclar/lisans/, copied unchanged
from koruma/kurulum/lisans/): which distributions are in the compiled program and which extra
license texts ship. The generator itself (full texts from package metadata, LGPL/GPL, stop on a
missing text) is shared by every Gelkansoft product (proje-baslama-talimatlari.md 8.3.2).

    python araclar/ucuncu_taraf.py [output]     # default: build/THIRD-PARTY-LICENSES.md
"""

import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from araclar.lisans.ucuncu_taraf import uret as ortak_uret  # noqa: E402
from pasteguard import AD, SURUM  # noqa: E402

TABLO = KOK / "site-bilgileri" / "yasal" / "third-party-en.md"
FLUENT = KOK / "pasteguard" / "arayuz" / "gelkansoft_tema" / "simgeler" / "LICENSE-fluentui.txt"

# Distributions whose code is in the compiled program (same list as the table).
DAGITIMLAR = [
    "PySide6", "PySide6_Essentials", "shiboken6", "comtypes", "pywin32", "mcp", "pydantic", "pydantic_core",
    "annotated-types", "typing-inspection", "typing_extensions", "anyio", "httpx2", "httpcore2", "h11", "idna",
    "starlette", "sse-starlette", "uvicorn", "click", "python-multipart", "jsonschema",
    "jsonschema-specifications", "referencing", "rpds-py", "attrs", "PyJWT", "truststore", "opentelemetry-api",
    "cryptography", "cffi", "pycparser", "certifi", "charset-normalizer", "httptools", "watchfiles", "websockets",
    "PyYAML", "Nuitka",
]


def uret(cikti, paket=None):
    """paket: the compiled dist folder; the generator then stops if a DLL without a notice (qt6pdf.dll) is
    still in it (proje-baslama-talimatlari.md 4.3, 8.5). python=True adds the OpenSSL block, the PySide6
    distribution Qt's third-party components."""
    return ortak_uret(urun=AD, surum=SURUM, tablo=TABLO, dagitimlar=DAGITIMLAR, cikti=cikti,
                      ek_metinler={"Fluent UI System Icons (MIT)": FLUENT}, lgpl=True, python=True, paket=paket)


if __name__ == "__main__":
    dist = KOK / "build" / f"{AD}.dist"
    yol = uret(Path(sys.argv[1]) if len(sys.argv) > 1 else KOK / "build" / "THIRD-PARTY-LICENSES.md",
               paket=dist if dist.is_dir() else None)
    print(f"{yol} ({yol.stat().st_size // 1024} KB)")
