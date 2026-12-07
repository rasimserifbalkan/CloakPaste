"""The only product-specific file of the Gelkansoft license client (koruma/lisans-standardi.md §4).

ed25519.py, lisans.py and etkinlestirme.py next to this file are the same in every Gelkansoft
product; a product changes only this file. Identities come from lisans-standardi.md §3 and never
change.

Public keys only. Private halves never come here: product license and activation keys live on the
server, the build key only on the build machine. Empty means "not set up yet": a compiled build
then keeps Pro off (Durum.YAPILANDIRILMAMIS) and araclar/derle.py refuses to produce a release.

Fields (every one is required; the shared files read them at call time):

| Field            | Type                  | Meaning                                                           | Read by |
|------------------|-----------------------|-------------------------------------------------------------------|---------|
| SITE_KODU        | str                   | Product folder on gelkansoft.com, Paddle custom_data.urun_kodu,  | lisans.makine_ozeti, lisans.durum_hesapla (GA-1 "u"), etkinlestirme (request "urun") |
|                  |                       | salt of the machine digest. Never changes.                        | |
| URUN_KODU        | int                   | Product number in the key body (lisans-standardi.md §3)           | lisans.anahtar_coz |
| ON_EK            | str                   | Key prefix, 2-4 capitals: "<ON_EK>-1-..."                         | lisans.anahtar_coz |
| KABUL_EDILEN_HAT | int                   | Key line this program accepts (1 at first sale)                   | lisans.anahtar_coz |
| URUN             | bytes (32) or None    | Public half of the product license key pair                       | the product (lisans.Anahtarlar) |
| ETKINLESTIRME    | {int: bytes (32)}     | GA-1 activation public keys by number k (shared by all products)  | the product (lisans.Anahtarlar) |
| DERLEME          | {int: bytes (32)}     | Exe integrity public keys by number k (shared by all products)    | the product's integrity check |
| LISANS_DOSYASI   | pathlib.Path          | Where the license file lives (product data folder)                | the product's license store |
"""

from ..yollar import veri_dizini

SITE_KODU = "cloakpaste"
URUN_KODU = 3
ON_EK = "CP"
KABUL_EDILEN_HAT = 1   # new product: no unprotected release to fence off

# Public halves, generated on the license server (gelkansoft.com session, 2026-09-29), permanent.
URUN = bytes.fromhex("9064967122b44ba45c387dfca100bd8013defbb5a4e99c6491708e0d8df59372")  # CP-1 product key
ETKINLESTIRME = {1: bytes.fromhex("afdc44fa132f97c760d08251d082a5d4a6a10b623108806cd5a3eb8af9437ecf")}  # GA-1 k=1
DERLEME = {1: bytes.fromhex("a0ee8cbfdfa3cec579c4efd57648fcdab58af1a25e182578a5bbbed37cdca0d4")}  # build key 1, generated 2026-09-27
# (araclar/imzala.py --anahtar-uret; private half only in %USERPROFILE%\.gelkansoft\derleme_anahtari.pem)

LISANS_DOSYASI = veri_dizini() / "lisans.json"
