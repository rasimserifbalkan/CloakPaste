"""Test-only issuer: builds PG-1 keys and GA-1 certificates exactly as the protocol describes,
with throwaway key pairs. Uses `cryptography` (a test dependency, never shipped)."""

import base64
import json
import struct
from datetime import date

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from pasteguard.lisans_istemcisi import lisans, urun_ayari


def b32(veri):
    return base64.b32encode(veri).decode("ascii").rstrip("=")


def cift():
    ozel = Ed25519PrivateKey.generate()
    return ozel, ozel.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def pg1(ozel, lisans_no=42, koltuk=3, urun=urun_ayari.URUN_KODU, hat=urun_ayari.KABUL_EDILEN_HAT, gun=date(2026, 9, 26),
        on_ek=urun_ayari.ON_EK):
    govde = struct.pack("<HBIHB", urun, hat, lisans_no, (gun - date(2026, 1, 1)).days, koltuk)
    return f"{on_ek}-1-{b32(govde + ozel.sign(govde))}"


def ga1(ozel, anahtar, makine, v, k=1, u=urun_ayari.SITE_KODU, gun=86400):
    veri = json.dumps({"k": k, "u": u, "a": lisans.anahtar_ozeti(anahtar), "m": makine,
                       "v": v, "y": v + 30 * gun, "b": v + 60 * gun},
                      separators=(",", ":"), sort_keys=True).encode()
    return f"GA-1-{b32(veri)}-{b32(ozel.sign(b'GA-1' + b'\n' + veri))}"
