"""CloakPaste as an MCP server (stdio) for Claude Desktop / Claude Code.

    python -m pasteguard.mcp_sunucu --kok D:\\Projects\\musteri [--kok ...]

Everything a tool returns enters Claude's context, so:
- no tool returns a real value; restoring goes only to disk or to the clipboard,
- Claude can only raise protection (add terms, enable types), never lower it,
- custom terms are never listed (the terms themselves are sensitive),
- files are reachable only under the --kok folders given at start-up.
stdout belongs to the MCP protocol: nothing is printed; the log goes to mcp.log.
"""

import argparse
import logging
import os
import secrets
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from .cekirdek import ayarlar as ayar_dosyasi
from .cekirdek import olaylar
from .cekirdek.ayarlar import temiz_sozluk
from .cekirdek.desenler import TURLER, Kural, kurallari_kur
from .cekirdek.maskele import YER_TUTUCU, geri_coz, maskele
from .cekirdek.tespit import tespit
from .lisans_istemcisi import urun_ayari
from .ozellikler import Ozellik, acik_mi
from .sistem.lisans_deposu import LisansDeposu
from . import gunluk
from .yollar import veri_dizini

log = logging.getLogger("pasteguard.mcp")

AZAMI_DOSYA = 2_000_000       # bytes
AZAMI_TERIM = 500             # per call
AZAMI_TERIM_UZUNLUK = 200

TALIMAT = """CloakPaste keeps secrets and personal data out of this conversation.
- To look at a local file that may hold secrets (.env, configs, logs, customer exports), use
  read_file_masked instead of reading it directly: values are replaced by placeholders such as
  [CP4F2A1B_EMAIL_1] (the prefix is random per session).
- Edit with the placeholders in place, then save with write_file_restored: the real values are
  put back on disk and never shown to you.
- copy_restored_to_clipboard puts restored text on the user's clipboard for pasting elsewhere.
- You can add sensitive terms the user names (add_custom_terms) and switch detection types on
  (enable_detection_types). Removing terms or switching types off is done by the user in the
  CloakPaste settings window, not here.
- Placeholders are only known within this server session."""


class Oturum:
    """State of one MCP session: allowed folders and the placeholder map (memory only)."""

    def __init__(self, kokler, dizin):
        self.kokler = [Path(k).resolve() for k in kokler]
        self.ayar_yolu = dizin / "ayarlar.json"
        self.olay_yolu = dizin / "olaylar.jsonl"
        self.eslesme = {}      # placeholder -> real value
        self.turu = {}         # placeholder -> (type, label), to re-mask known values
        # Random per-session prefix: "[EMAIL_1]" already written in a file can never be one of
        # ours, so restoring never turns such literal text into another file's real value.
        self.onek = f"CP{secrets.token_hex(3).upper()}_"
        self.ayrilmis = set()  # our-prefix names seen but unknown: never handed out later
        self.lisans = LisansDeposu(dizin / urun_ayari.LISANS_DOSYASI.name)

    def izinli(self, ozellik):
        """Asks the feature table on every call, with a license verified by this process itself
        (not taken from the tray app)."""
        durum = self.lisans.durum().durum
        if not acik_mi(ozellik, durum.pro):
            raise ToolError("CloakPaste Pro is required for the Claude integration "
                            f"(license: {durum.value}). Activate it in CloakPaste > Help > License.")

    # -- helpers ---------------------------------------------------------------

    def ayarlar(self):
        a, bozuk = ayar_dosyasi.yukle(self.ayar_yolu)
        if bozuk:
            log.warning("settings file was unreadable; defaults in use")
        return a

    def kurallar(self):
        """Values this session already knows come first: they are masked wherever they occur,
        even where no rule would match (e.g. "note <password>" or "X<term>X" written back by
        write_file_restored). Otherwise a write followed by a read would reveal them."""
        a = self.ayarlar()
        return self._bilinen_kurallar() + kurallari_kur(a.kapali_turler, a.sozluk)

    def _bilinen_kurallar(self):
        gruplar = {}
        for yt, deger in self.eslesme.items():
            if deger:
                gruplar.setdefault(self.turu[yt], []).append(deger)
        return tuple(Kural(tur, etiket, bul=_birebir_bulucu(degerler))
                     for (tur, etiket), degerler in gruplar.items())

    def _yer_tutuculari_gor(self, metin):
        for m in YER_TUTUCU.finditer(metin):
            yt = m.group(0)
            if yt.startswith("[" + self.onek) and yt not in self.eslesme:
                self.ayrilmis.add(yt)

    def yol(self, verilen):
        """Resolve a path and require it to sit under an allowed folder (symlinks resolved)."""
        if not self.kokler:
            raise ToolError("No folders are shared with CloakPaste. Start the server with --kok <folder>.")
        p = Path(verilen)
        if not p.is_absolute():
            if len(self.kokler) != 1:
                raise ToolError("Use an absolute path; allowed folders: " + ", ".join(map(str, self.kokler)))
            p = self.kokler[0] / p
        hedef = p.resolve()
        if not any(hedef == k or hedef.is_relative_to(k) for k in self.kokler):
            raise ToolError("Path is outside the allowed folders: " + ", ".join(map(str, self.kokler)))
        return hedef

    def maskele(self, metin):
        self._yer_tutuculari_gor(metin)
        bulgular = tespit(metin, self.kurallar())
        maskeli, self.eslesme = maskele(metin, bulgular, self.eslesme, self.onek, self.ayrilmis)
        ters = {deger: yt for yt, deger in self.eslesme.items()}
        for b in bulgular:
            self.turu.setdefault(ters[metin[b.bas:b.son]], (b.tur, b.etiket))
        return maskeli, dict(Counter(b.tur for b in bulgular))

    def geri_coz(self, metin):
        """(restored text, restored count, our-prefix placeholders this session does not know).
        Placeholder-like text without our prefix is ordinary file content and left alone."""
        self._yer_tutuculari_gor(metin)
        bilinen, bilinmeyen = 0, []
        for m in YER_TUTUCU.finditer(metin):
            if m.group(0) in self.eslesme:
                bilinen += 1
            elif m.group(0).startswith("[" + self.onek) and m.group(0) not in bilinmeyen:
                bilinmeyen.append(m.group(0))
        return geri_coz(metin, self.eslesme), bilinen, bilinmeyen

    def olay(self, olay, turler=None):
        try:
            olaylar.yaz(self.olay_yolu, olay, "mcp", turler)
        except OSError as e:
            log.error("event not written: %s", e)


def _birebir_bulucu(degerler):
    """Exact, case-sensitive occurrences of known values, longest first."""
    sirali = sorted(set(degerler), key=len, reverse=True)

    def bul(metin):
        for deger in sirali:
            i = metin.find(deger)
            while i != -1:
                yield i, i + len(deger)
                i = metin.find(deger, i + len(deger))

    return bul


def sunucu_kur(kokler, dizin):
    o = Oturum(kokler, dizin)
    sunucu = MCPServer("pasteguard", instructions=TALIMAT)
    salt_okur = ToolAnnotations(read_only_hint=True, open_world_hint=False)

    @sunucu.tool(annotations=salt_okur)
    def scan_text(text: str) -> dict:
        """Report which kinds of sensitive data a text contains (type, position, counts).
        Values are not returned."""
        o.izinli(Ozellik.MCP)
        bulgular = tespit(text, o.kurallar())
        return {
            "findings": [{"type": b.tur, "start": b.bas, "end": b.son} for b in bulgular],
            "counts": dict(Counter(b.tur for b in bulgular)),
        }

    @sunucu.tool(annotations=salt_okur)
    def mask_text(text: str) -> dict:
        """Replace sensitive values in a text with placeholders like [EMAIL_1]. The mapping stays
        in this server session so write_file_restored / copy_restored_to_clipboard can undo it."""
        o.izinli(Ozellik.MCP)
        maskeli, sayilar = o.maskele(text)
        if sayilar:
            o.olay("maskele", sayilar)
        return {"masked": maskeli, "counts": sayilar}

    @sunucu.tool(annotations=salt_okur)
    def read_file_masked(path: str) -> dict:
        """Read a UTF-8 text file from an allowed folder with every sensitive value replaced by a
        placeholder. Use this instead of reading .env, config, log or data files directly."""
        o.izinli(Ozellik.MCP)
        hedef = o.yol(path)
        if not hedef.is_file():
            raise ToolError(f"Not a file: {hedef}")
        if hedef.stat().st_size > AZAMI_DOSYA:
            raise ToolError(f"File is larger than {AZAMI_DOSYA} bytes")
        try:
            metin = hedef.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            raise ToolError("Not a UTF-8 text file") from None
        maskeli, sayilar = o.maskele(metin)
        if sayilar:
            o.olay("maskele", sayilar)
        log.info("read_file_masked: %s", dict(sayilar))
        return {"path": str(hedef), "content": maskeli, "counts": sayilar}

    @sunucu.tool(annotations=ToolAnnotations(destructive_hint=True, open_world_hint=False))
    def write_file_restored(path: str, content: str, overwrite: bool = False) -> dict:
        """Write text to a file in an allowed folder, first putting the real values back in place
        of this session's placeholders. The restored content is not returned. Keeps the existing
        file's line endings and BOM. Refuses to replace an existing file unless overwrite=true."""
        o.izinli(Ozellik.MCP)
        hedef = o.yol(path)
        if hedef.exists() and not overwrite:
            raise ToolError(f"File exists: {hedef}. Pass overwrite=true to replace it.")
        if not hedef.parent.is_dir():
            raise ToolError(f"Folder does not exist: {hedef.parent}")
        satir_sonu, bom = "\n", False
        if hedef.is_file():
            eski = hedef.read_bytes()
            satir_sonu = "\r\n" if b"\r\n" in eski else "\n"
            bom = eski.startswith(b"\xef\xbb\xbf")
        acik, sayi, bilinmeyen = o.geri_coz(content)
        gecici = hedef.with_name(hedef.name + ".pgtmp")
        with open(gecici, "w", encoding="utf-8-sig" if bom else "utf-8", newline=satir_sonu) as f:
            f.write(acik)
        os.replace(gecici, hedef)
        o.olay("geri_coz")
        log.info("write_file_restored: %d restored, %d unknown", sayi, len(bilinmeyen))
        return {"path": str(hedef), "restored": sayi, "unknown_placeholders": bilinmeyen}

    @sunucu.tool(annotations=ToolAnnotations(destructive_hint=True, open_world_hint=False))
    def copy_restored_to_clipboard(text: str) -> dict:
        """Put the text on the user's clipboard with this session's placeholders replaced by the
        real values, so the user can paste it elsewhere. The restored text is not returned."""
        o.izinli(Ozellik.MCP)
        from .sistem import pano
        acik, sayi, bilinmeyen = o.geri_coz(text)
        try:
            pano.yaz(acik)
        except OSError as e:
            raise ToolError(f"Clipboard not available: {type(e).__name__}") from None
        o.olay("geri_coz")
        return {"restored": sayi, "unknown_placeholders": bilinmeyen}

    @sunucu.tool(annotations=ToolAnnotations(idempotent_hint=True, open_world_hint=False))
    def add_custom_terms(terms: list[str]) -> dict:
        """Add sensitive terms (customer names, project code names, internal host names) to
        CloakPaste's dictionary, for this server and the tray app. Case-insensitive, whole words.
        Terms are never listed back."""
        o.izinli(Ozellik.MCP)
        if len(terms) > AZAMI_TERIM:
            raise ToolError(f"At most {AZAMI_TERIM} terms per call")
        if any(len(t) > AZAMI_TERIM_UZUNLUK for t in terms):
            raise ToolError(f"A term may have at most {AZAMI_TERIM_UZUNLUK} characters")
        a = o.ayarlar()
        once = len(a.sozluk)
        a.sozluk = temiz_sozluk(a.sozluk + list(terms))
        ayar_dosyasi.kaydet(a, o.ayar_yolu)
        log.info("add_custom_terms: %d added", len(a.sozluk) - once)
        return {"added": len(a.sozluk) - once, "total": len(a.sozluk)}

    @sunucu.tool(
        annotations=ToolAnnotations(idempotent_hint=True, open_world_hint=False),
        description=f"Switch detection types on. Valid types: {', '.join(TURLER)}. "
                    "Switching a type off is only possible in the CloakPaste settings window.")
    def enable_detection_types(types: list[str]) -> dict:
        o.izinli(Ozellik.MCP)
        gecersiz = [t for t in types if t not in TURLER]
        if gecersiz:
            raise ToolError(f"Unknown types {gecersiz}; valid: {list(TURLER)}")
        a = o.ayarlar()
        a.kapali_turler = [t for t in a.kapali_turler if t not in types]
        ayar_dosyasi.kaydet(a, o.ayar_yolu)
        return {"enabled": list(types), "still_disabled": a.kapali_turler}

    @sunucu.tool(annotations=salt_okur)
    def get_protection_status() -> dict:
        """Which detection types are on, how many custom terms exist (not the terms), which
        folders are shared, and how many placeholders this session holds."""
        a = o.ayarlar()
        durum = o.lisans.durum().durum
        return {
            "license": durum.value,
            "pro": durum.pro,
            "detection_types": {t: t not in a.kapali_turler for t in TURLER},
            "custom_term_count": len(a.sozluk),
            "allowed_folders": [str(k) for k in o.kokler],
            "session_placeholders": len(o.eslesme),
        }

    @sunucu.tool(annotations=salt_okur)
    def get_activity_summary(days: int = 7) -> dict:
        """Counts of CloakPaste events (alerts, masked, ignored, restored) and finding types over
        the last `days` days, from the tray app and this server. No values are stored."""
        o.izinli(Ozellik.MCP)
        days = max(1, min(days, 365))
        sayac, turler = olaylar.ozet(olaylar.oku(o.olay_yolu, 100_000), datetime.now() - timedelta(days=days))
        return {"days": days, "events": sayac, "types_in_alerts": turler}

    return sunucu


def main(argv=None):
    ayrac = argparse.ArgumentParser(prog="pasteguard.mcp_sunucu")
    ayrac.add_argument("--kok", action="append", default=[],
                       help="folder CloakPaste may read and write (repeatable)")
    args = ayrac.parse_args(argv)
    dizin = veri_dizini()
    gunluk.kur(dizin / "mcp.log")
    gunluk.cokme_kancalari(dizin / "mcp-cokme.log")
    log.info("mcp server started, %d folder(s)", len(args.kok))
    sunucu_kur(args.kok, dizin).run("stdio")


if __name__ == "__main__":
    sys.exit(main())
