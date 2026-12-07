"""MCP server end to end: a real stdio client starts the server in a subprocess.
Data dir and shared folder are temporary; the clipboard tool is not called here."""

import json
import os
import re
import sys
from pathlib import Path

import anyio
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from pasteguard import AD

KOK_DIZIN = Path(__file__).resolve().parent.parent

SIFRE = "s3cr3tP4ss"
EPOSTA = "ali.veli@firma.com.tr"
TERIM = "Proje Kartal"
ENV = f"DB_PASSWORD={SIFRE}\r\nADMIN={EPOSTA}\r\nDEBUG=true\r\n"


def _calistir(kok, veri, senaryo):
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "pasteguard.mcp_sunucu", "--kok", str(kok)],
        env={**os.environ, "LOCALAPPDATA": str(veri)}, cwd=str(KOK_DIZIN))
    yanitlar = []

    async def ana():
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()

                async def cagir(ad, **arg):
                    sonuc = await s.call_tool(ad, arg)
                    metin = "".join(c.text for c in sonuc.content)
                    yanitlar.append(metin)
                    return sonuc.is_error, (json.loads(metin) if not sonuc.is_error else metin)

                await senaryo(s, cagir)

    anyio.run(ana)
    return yanitlar


def test_mcp_senaryo(tmp_path):
    kok, veri = tmp_path / "paylasilan", tmp_path / "veri"
    kok.mkdir()
    (kok / ".env").write_bytes(ENV.encode("utf-8"))
    SABLON = 'ornek = "[EMAIL_1] adresine yaz"\n'
    (kok / "sablon.py").write_text(SABLON, encoding="utf-8")
    (tmp_path / "gizli.txt").write_text(SIFRE, encoding="utf-8")
    sonuclar = {}

    async def senaryo(s, cagir):
        sonuclar["araclar"] = {a.name for a in (await s.list_tools()).tools}
        sonuclar["oku"] = await cagir("read_file_masked", path=".env")
        icerik = sonuclar["oku"][1]["content"]
        sifre_yt = re.search(r"DB_PASSWORD=(\[[^\]]+\])", icerik).group(1)
        eposta_yt = re.search(r"ADMIN=(\[[^\]]+\])", icerik).group(1)
        onek = sifre_yt[1:sifre_yt.index("SECRET_1")]
        sonuclar["yt"] = (sifre_yt, eposta_yt, onek)
        yeni = icerik.replace("DEBUG=true", "DEBUG=false") + f"OWNER={eposta_yt}\n"
        sonuclar["yaz_var"] = await cagir("write_file_restored", path=".env", content=yeni)
        sonuclar["yaz"] = await cagir("write_file_restored", path=".env", content=yeni, overwrite=True)
        sonuclar["yeni_dosya"] = await cagir("write_file_restored", path="kopya.env",
                                             content=f"X={sifre_yt} [{onek}NAME_9] [EMAIL_1]")
        # Regression: a restored value in a spot no rule matches must be masked again on read.
        await cagir("write_file_restored", path="not.txt", content=f"not {sifre_yt} bitti")
        sonuclar["geri_oku"] = await cagir("read_file_masked", path="not.txt")
        # Regression: literal "[EMAIL_1]" already in a file stays literal when written back.
        sonuclar["sablon_oku"] = await cagir("read_file_masked", path="sablon.py")
        await cagir("write_file_restored", path="sablon.py", content=sonuclar["sablon_oku"][1]["content"],
                    overwrite=True)
        sonuclar["disari"] = await cagir("read_file_masked", path=str(tmp_path / "gizli.txt"))
        sonuclar["gezinme"] = await cagir("read_file_masked", path="../gizli.txt")
        sonuclar["terim"] = await cagir("add_custom_terms", terms=[TERIM, "  proje   kartal "])
        sonuclar["maske"] = await cagir("mask_text", text=f"{TERIM} raporu hazır")
        terim_yt = sonuclar["maske"][1]["masked"].split()[0]
        await cagir("write_file_restored", path="terim.txt", content=f"X{terim_yt}X")
        sonuclar["terim_oku"] = await cagir("read_file_masked", path="terim.txt")
        sonuclar["tur_hata"] = await cagir("enable_detection_types", types=["yok_boyle"])
        sonuclar["durum"] = await cagir("get_protection_status")
        sonuclar["ozet"] = await cagir("get_activity_summary", days=7)

    yanitlar = _calistir(kok, veri, senaryo)

    assert len(sonuclar["araclar"]) == 9
    hata, oku = sonuclar["oku"]
    assert not hata and oku["counts"] == {"gizli": 1, "eposta": 1}
    sifre_yt, eposta_yt, onek = sonuclar["yt"]
    assert re.fullmatch(r"CP[0-9A-F]{6}_", onek), onek
    assert sifre_yt == f"[{onek}SECRET_1]" and eposta_yt == f"[{onek}EMAIL_1]"

    assert sonuclar["yaz_var"][0], "existing file must not be replaced without overwrite"
    hata, yaz = sonuclar["yaz"]
    assert not hata and yaz["restored"] == 3 and yaz["unknown_placeholders"] == []
    disk = (kok / ".env").read_bytes().decode("utf-8")
    assert disk == f"DB_PASSWORD={SIFRE}\r\nADMIN={EPOSTA}\r\nDEBUG=false\r\nOWNER={EPOSTA}\r\n"

    hata, kopya = sonuclar["yeni_dosya"]
    assert not hata and kopya["unknown_placeholders"] == [f"[{onek}NAME_9]"]  # plain [EMAIL_1] is not ours
    assert (kok / "kopya.env").read_text(encoding="utf-8") == f"X={SIFRE} [{onek}NAME_9] [EMAIL_1]"

    assert (kok / "not.txt").read_text(encoding="utf-8") == f"not {SIFRE} bitti"
    assert sonuclar["geri_oku"][1]["content"] == f"not {sifre_yt} bitti"
    assert (kok / "terim.txt").read_text(encoding="utf-8") == f"X{TERIM}X"
    assert TERIM not in sonuclar["terim_oku"][1]["content"]
    assert (kok / "sablon.py").read_text(encoding="utf-8") == SABLON

    assert sonuclar["disari"][0] and "outside the allowed folders" in sonuclar["disari"][1]
    assert sonuclar["gezinme"][0] and "outside the allowed folders" in sonuclar["gezinme"][1]

    assert sonuclar["terim"][1] == {"added": 1, "total": 1}
    assert sonuclar["maske"][1]["masked"] == f"[{onek}TERM_1] raporu hazır"
    assert json.loads((veri / AD / "ayarlar.json").read_text(encoding="utf-8"))["sozluk"] == [TERIM]
    assert sonuclar["tur_hata"][0]

    durum = sonuclar["durum"][1]
    assert durum["custom_term_count"] == 1 and all(durum["detection_types"].values())
    assert sonuclar["ozet"][1]["events"]["maskele"] == 4   # .env, not.txt, mask_text, terim.txt
    assert sonuclar["ozet"][1]["events"]["geri_coz"] == 5  # every successful write (the refused one is not)

    # Nothing the server said may contain a real value.
    for yanit in yanitlar:
        for deger in (SIFRE, EPOSTA, TERIM):
            assert deger not in yanit, (deger, yanit[:200])
    olay_dosyasi = (veri / AD / "olaylar.jsonl").read_text(encoding="utf-8")
    assert all(d not in olay_dosyasi for d in (SIFRE, EPOSTA, TERIM))
    # Log leak test (proje-baslama-talimatlari.md 5.6, [M]): the server's own log holds no value either.
    gunluk = (veri / AD / "mcp.log").read_text(encoding="utf-8")
    assert "mcp server started" in gunluk
    assert all(d not in gunluk for d in (SIFRE, EPOSTA, TERIM)), gunluk


def test_klasor_verilmezse_dosya_araci_calismaz(tmp_path):
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "pasteguard.mcp_sunucu"],
        env={**os.environ, "LOCALAPPDATA": str(tmp_path)}, cwd=str(KOK_DIZIN))
    sonuc = {}

    async def ana():
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                sonuc["r"] = await s.call_tool("read_file_masked", {"path": "C:/Windows/win.ini"})

    anyio.run(ana)
    assert sonuc["r"].is_error and "No folders are shared" in sonuc["r"].content[0].text


def test_pro_yoksa_araclar_reddedilir(tmp_path, monkeypatch):
    """As in a release build without a license: only the status tool answers."""
    from pasteguard import mcp_sunucu
    from pasteguard.sistem import derleme
    from pasteguard.sistem.lisans_deposu import LisansDeposu
    monkeypatch.setattr(derleme, "derlenmis", lambda: True)
    monkeypatch.setattr(LisansDeposu, "butunluk_tamam", lambda self: True)
    sunucu = mcp_sunucu.sunucu_kur([str(tmp_path)], tmp_path)
    sonuc = {}

    async def ana():
        durum = await sunucu.call_tool("get_protection_status", {})
        sonuc["durum"] = durum
        for ad, arg in (("mask_text", {"text": "a@firma.com"}), ("read_file_masked", {"path": "x"}),
                        ("add_custom_terms", {"terms": ["X"]}), ("get_activity_summary", {})):
            try:
                await sunucu.call_tool(ad, arg)
                sonuc[ad] = "calisti"
            except Exception as e:
                sonuc[ad] = str(e)

    anyio.run(ana)
    for ad in ("mask_text", "add_custom_terms", "get_activity_summary"):
        assert sonuc[ad] == "calisti", (ad, sonuc[ad])
    assert f"{AD} Pro is required" not in sonuc["read_file_masked"]
    durum = json.loads(sonuc["durum"].content[0].text)
    assert durum["pro"] is False and durum["license"] == "ucretsiz"
