import pytest

from pasteguard.cekirdek.hedef import adres_hedefi, hedef, tarayici_mi


@pytest.mark.parametrize("yol,baslik,beklenen", [
    # Observed on the dev machine, 2026-09-26.
    (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
     "Claude code yi npm ile kurma - Claude - Google Chrome", "claude"),
    (r"C:\x\chrome.exe", "ChatGPT - Google Chrome", "chatgpt"),
    (r"C:\x\firefox.exe", "Sohbet \u2014 Google Gemini \u2014 Mozilla Firefox", "gemini"),
    (r"C:\x\msedge.exe", "Microsoft Copilot: Your AI companion - Personal - Microsoft\u200b Edge", "copilot"),
    (r"C:\x\msedge.exe", "Yeni sohbet - Claude - İş - Microsoft\u200b Edge", "claude"),
    (r"C:\Users\u\AppData\Local\AnthropicClaude\claude.exe", "Claude", "claude"),
    # Observed 2026-09-27 after installing Claude Desktop 2.9939.2:
    (r"C:\Users\u\AppData\Local\AnthropicClaude\app-2.9939.2\claude.exe", "Claude", "claude"),
    (r"C:\x\ChatGPT.exe", "", "chatgpt"),
])
def test_ai_hedefi(yol, baslik, beklenen):
    assert hedef(yol, baslik) == beklenen


@pytest.mark.parametrize("yol,baslik", [
    (r"C:\x\chrome.exe", "Claude - Wikipedia - Google Chrome"),       # article about Claude
    (r"C:\x\chrome.exe", "Google Chrome"),
    (r"C:\x\Code.exe", "main.py - Claude - Visual Studio Code"),      # not a browser
    (r"C:\x\notepad.exe", "ChatGPT"),
    # The Claude Code CLI is also claude.exe (VS Code extension native binary), not a chat window:
    (r"c:\Users\u\.vscode\extensions\anthropic.claude-code-2.1.283-win32-x64\resources\native-binary\claude.exe", ""),
    ("", ""),
    (None, None),
])
def test_ai_degil(yol, baslik):
    assert hedef(yol, baslik) is None


@pytest.mark.parametrize("adres,beklenen", [
    ("chatgpt.com/c/68f1a2b3-1234", "chatgpt"),
    ("https://chatgpt.com/", "chatgpt"),
    ("www.chatgpt.com", "chatgpt"),
    ("chat.openai.com/c/abc", "chatgpt"),
    ("claude.ai/chat/abc", "claude"),
    ("gemini.google.com/app", "gemini"),
    ("https://copilot.microsoft.com/chats/x", "copilot"),
    ("CLAUDE.AI/new", "claude"),
    ("notchatgpt.com/c/1", None),                 # not a subdomain
    ("chatgpt.com.evil.example/x", None),
    ("google.com/search?q=chatgpt.com", None),
    ("chatgpt nasıl kullanılır", None),           # search text typed in the omnibox
    ("merhaba claude.ai", None),                  # page text, not a URL
    ("", None),
    (None, None),
])
def test_adres_hedefi(adres, beklenen):
    assert adres_hedefi(adres) == beklenen


def test_tarayici_mi():
    assert tarayici_mi(r"C:\x\chrome.exe") and tarayici_mi(r"C:\x\MSEDGE.EXE")
    assert not tarayici_mi(r"C:\x\Code.exe") and not tarayici_mi(None)


def test_animasyon_ayari_okunur():
    """Windows 'Animation effects' is read (5.15.2); the value is a bool either way."""
    from pasteguard.sistem.pencere import animasyonlar_acik
    assert animasyonlar_acik() in (True, False)
