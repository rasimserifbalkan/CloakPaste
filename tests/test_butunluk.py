import struct
import sys

import pytest
from cryptography.hazmat.primitives import serialization

from araclar import imzala
from pasteguard.cekirdek import butunluk
from pasteguard.lisans_istemcisi.urun_ayari import SITE_KODU
from tests.lisans_yardimci import cift


def _imzasiz(veri):
    """python.exe carries the PSF's Authenticode signature; drop it to get an unsigned PE
    like Nuitka's output."""
    veri = bytearray(veri)
    _, guvenlik, tablo = butunluk._alanlar(veri)
    if tablo is not None:
        del veri[tablo:]
        struct.pack_into("<II", veri, guvenlik, 0, 0)
    return bytes(veri)


@pytest.fixture
def imzali(tmp_path):
    """A real PE (copy of python.exe) signed with a throwaway build key."""
    ozel, acik = cift()
    pem = tmp_path / "derleme.pem"
    pem.write_bytes(ozel.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                       serialization.NoEncryption()))
    exe = tmp_path / "PasteGuard.exe"
    exe.write_bytes(_imzasiz(open(sys.executable, "rb").read()))
    imzala.imzala(exe, pem)
    return exe, {1: acik}, pem


def _dogrula(veri, anahtarlar):
    return butunluk.dogrula(bytes(veri), SITE_KODU, anahtarlar)


def test_imzali_gecerli_imzasiz_degil(imzali, tmp_path):
    exe, anahtarlar, _ = imzali
    assert _dogrula(exe.read_bytes(), anahtarlar)
    assert not _dogrula(_imzasiz(open(sys.executable, "rb").read()), anahtarlar)
    assert not _dogrula(exe.read_bytes(), {2: anahtarlar[1]})          # unknown key number
    assert not _dogrula(exe.read_bytes(), {1: cift()[1]})               # other build key
    assert not butunluk.dogrula(exe.read_bytes(), "blockfocus", anahtarlar)  # other product's site code


def test_tek_bayt_degisince_reddedilir(imzali):
    exe, anahtarlar, _ = imzali
    veri = bytearray(exe.read_bytes())
    veri[len(veri) // 2] ^= 0x01
    assert not _dogrula(veri, anahtarlar)


def test_authenticode_alanlari_disarida(imzali):
    exe, anahtarlar, _ = imzali
    veri = bytearray(exe.read_bytes())
    denetim, guvenlik, _ = butunluk._alanlar(veri)
    struct.pack_into("<I", veri, denetim, 0xDEADBEEF)                    # CheckSum rewritten
    veri += b"\0" * (-len(veri) % 8)                                     # Authenticode alignment
    tablo = len(veri)
    veri += b"\x30\x82" + b"\x11" * 200                                  # stand-in certificate table
    struct.pack_into("<II", veri, guvenlik, tablo, len(veri) - tablo)
    assert _dogrula(veri, anahtarlar)
    veri[100] ^= 1                                                       # but the image is covered
    assert not _dogrula(veri, anahtarlar)


def test_iki_kez_imzalanmaz(imzali):
    exe, _, pem = imzali
    with pytest.raises(SystemExit):
        imzala.imzala(exe, pem)


def test_pe_olmayan_dosya():
    assert not _dogrula(b"not a pe file" * 10, {1: cift()[1]})
    assert not _dogrula(b"MZ" + b"\0" * 100, {1: cift()[1]})
