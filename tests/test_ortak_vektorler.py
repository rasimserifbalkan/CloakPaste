"""Shared license test vectors (proje-baslama-talimatlari.md 6.9): the canonical client's own
checks run against this product's copy. Skipped where the gelkansoft.com repo is absent."""

import subprocess
import sys
from pathlib import Path

import pytest

TEST = Path(r"D:\Projects\gelkansoft.com\koruma\istemci\testler\test_istemci.py")
KLASOR = Path(__file__).resolve().parents[1] / "pasteguard" / "lisans_istemcisi"


@pytest.mark.skipif(not TEST.exists(), reason="gelkansoft.com repo not on this machine")
def test_ortak_vektorler_geciyor():
    r = subprocess.run([sys.executable, str(TEST), "--klasor", str(KLASOR)],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert "[KALDI]" not in r.stdout


def test_ortak_dosyalar_surum_satirli():
    """The four shared files carry the canonical header: nobody patched them locally."""
    from pasteguard import lisans_istemcisi
    assert lisans_istemcisi.SURUM
    for ad in ("__init__.py", "ed25519.py", "lisans.py", "etkinlestirme.py"):
        ilk = (KLASOR / ad).read_text(encoding="utf-8").splitlines()[0]
        assert ilk.startswith(f"# Gelkansoft lisans istemcisi v{lisans_istemcisi.SURUM}"), ad
