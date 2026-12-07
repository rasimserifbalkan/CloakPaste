"""Decide whether the foreground window is an AI chat, from process name and window title."""

import re

# Desktop apps: executable name (lower case) -> (AI id, folder the exe must sit in, or None).
# Claude Desktop VERIFIED 2026-09-27: %LOCALAPPDATA%\AnthropicClaude\app-<version>\claude.exe, window
# title "Claude". The folder is required because the Claude Code CLI (e.g. the VS Code extension's
# native binary) is also called claude.exe and is not a chat window.
# ChatGPT and Copilot UNVERIFIED: Microsoft Store only, and the dev machine (Windows 10 LTSC) has
# no Store. Their site texts must not claim desktop support until tested.
MASAUSTU = {
    "claude.exe": ("claude", "anthropicclaude"),
    "chatgpt.exe": ("chatgpt", None),
    "copilot.exe": ("copilot", None),
    "microsoft.copilot.exe": ("copilot", None),
}

# Browser executable -> how many trailing title segments to skip before the site name.
# Edge inserts a profile segment ("... - Personal - Microsoft Edge"), so the site name
# is either of the last two segments there.
TARAYICILAR = {
    "chrome.exe": 1, "brave.exe": 1, "vivaldi.exe": 1, "opera.exe": 1, "firefox.exe": 1,
    "msedge.exe": 2,
}

# Site name as it appears as a title segment.
# Verified 2026-09-26 in Chrome: "<conversation> - Claude - Google Chrome".
# UNVERIFIED: ChatGPT conversation tabs may carry only the conversation title (no site
# segment); those are missed until URL detection (UI Automation) lands.
SITELER = {
    "Claude": "claude",
    "ChatGPT": "chatgpt",
    "Gemini": "gemini",
    "Google Gemini": "gemini",
    "Copilot": "copilot",
    "Microsoft Copilot": "copilot",
}

_AYIRICI = re.compile(r" [-–—] ")


def _exe(surec_yolu):
    return re.split(r"[\\/]", surec_yolu or "")[-1].lower()


def _site(parca):
    parca = parca.replace("​", "").strip()
    if parca in SITELER:
        return SITELER[parca]
    if parca.startswith("Microsoft Copilot"):  # "Microsoft Copilot: Your AI companion"
        return "copilot"
    return None


def hedef(surec_yolu, baslik):
    """Return an AI app id ("claude", "chatgpt", ...) or None."""
    exe = _exe(surec_yolu)
    if exe in MASAUSTU:
        ai, klasor = MASAUSTU[exe]
        klasorler = [k.lower() for k in re.split(r"[\\/]", surec_yolu)[:-1]]
        return ai if klasor is None or klasor in klasorler else None
    kac = TARAYICILAR.get(exe)
    if kac is None or not baslik:
        return None
    parcalar = _AYIRICI.split(baslik)[:-1]  # drop the browser name segment
    for parca in parcalar[-kac:]:
        if (sonuc := _site(parca)) is not None:
            return sonuc
    return None


# Host of the address bar -> AI app. A subdomain counts ("www.chatgpt.com").
ADRESLER = {
    "chatgpt.com": "chatgpt",
    "chat.openai.com": "chatgpt",
    "claude.ai": "claude",
    "gemini.google.com": "gemini",
    "copilot.microsoft.com": "copilot",
}

# The address bar value is only trusted when it looks like a URL. Without an address bar
# (full screen, app mode) the first edit box may be a page field holding user text.
_ADRES = re.compile(r"(?:https?://)?([a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63})+)(?::\d{1,5})?(?:[/?#]|$)", re.IGNORECASE)


def tarayici_mi(surec_yolu):
    return _exe(surec_yolu) in TARAYICILAR


def adres_mi(deger):
    """True when an edit box value looks like an address, not free text from a page field."""
    return _ADRES.match((deger or "").strip()) is not None


def adres_hedefi(adres):
    """AI app id for an address bar value (Chrome omits the scheme), or None."""
    m = _ADRES.match((adres or "").strip())
    if m is None:
        return None
    host = m.group(1).lower()
    for alan, ai in ADRESLER.items():
        if host == alan or host.endswith("." + alan):
            return ai
    return None
