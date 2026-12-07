"""Build-time integrity signing (koruma/butunluk-imzasi.md section 5).

    python araclar/imzala.py --anahtar-uret        # once per build machine; never overwrites
    python araclar/imzala.py <exe>                 # append the signature block
    python araclar/imzala.py --dogrula <exe>       # verify with the product's own code

The private key stays in %USERPROFILE%\\.gelkansoft\\derleme_anahtari.pem (never the repo,
package or server). Uses `cryptography` for signing: a build dependency, not shipped.
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from pasteguard.cekirdek import butunluk  # noqa: E402
from pasteguard.lisans_istemcisi.urun_ayari import SITE_KODU  # noqa: E402

VARSAYILAN_ANAHTAR = Path(os.environ.get("USERPROFILE", Path.home())) / ".gelkansoft" / "derleme_anahtari.pem"
ANAHTAR_NO = 1


def anahtar_uret(yol):
    if yol.exists():
        sys.exit(f"{yol} already exists; a build key is never overwritten.")
    yol.parent.mkdir(parents=True, exist_ok=True)
    ozel = Ed25519PrivateKey.generate()
    yol.write_bytes(ozel.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                       serialization.NoEncryption()))
    acik = ozel.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    print(f"key written: {yol}\npublic key (urun_ayari.DERLEME[{ANAHTAR_NO}]): {acik.hex()}")
    print("Keep an encrypted backup of the private key elsewhere.")


def imzala(exe, anahtar_yolu, k=ANAHTAR_NO):
    veri = exe.read_bytes()
    if butunluk.blok_bul(veri) is not None:
        sys.exit("already signed")
    if butunluk._alanlar(veri)[2] is not None:
        sys.exit("has an Authenticode table: add our block before Authenticode signing")
    ozel = serialization.load_pem_private_key(anahtar_yolu.read_bytes(), password=None)
    imza = ozel.sign(butunluk.mesaj(SITE_KODU, butunluk.ozet(veri, len(veri))))
    exe.write_bytes(veri + imza + bytes([k]) + b"\0\0\0" + butunluk.SIHIR)


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("exe", nargs="?", type=Path)
    a.add_argument("--dogrula", action="store_true")
    a.add_argument("--anahtar-uret", action="store_true")
    a.add_argument("--anahtar", type=Path, default=VARSAYILAN_ANAHTAR)
    args = a.parse_args(argv)
    if args.anahtar_uret:
        return anahtar_uret(args.anahtar)
    if args.exe is None:
        a.error("exe path required")
    if args.dogrula:
        from pasteguard.lisans_istemcisi.urun_ayari import DERLEME
        tamam = butunluk.dogrula(args.exe.read_bytes(), SITE_KODU, DERLEME)
        print("valid" if tamam else "INVALID")
        return 0 if tamam else 1
    imzala(args.exe, args.anahtar)
    print(f"signed: {args.exe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
