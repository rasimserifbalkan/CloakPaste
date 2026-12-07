# CloakPaste

**CloakPaste** is a Windows system-tray application and MCP (Model Context Protocol) server that detects sensitive data before it is pasted into AI chats (ChatGPT, Claude, Gemini, Copilot) and masks it locally. All scanning, masking, and restoration run 100% locally on your machine — clipboard content is never sent over the network.

All features are **Free & Open Source** under the [MIT License](LICENSE).

- **Website:** https://gelkansoft.com/cloakpaste/
- **Repository:** https://github.com/rasimserifbalkan/CloakPaste

## Features

- **Real-time Clipboard Detection:** Detects emails, credit cards, IBANs, API keys/tokens, phone numbers, national IDs, and custom terms.
- **Target Recognition:** Identifies when you switch to an AI chat in supported browsers (ChatGPT, Claude, Gemini, Copilot) or desktop apps.
- **One-Click Masking, Restore & Undo:** Replaces sensitive values with placeholders such as `[EMAIL_1]` or `[CARD_1]`, restores placeholders in AI replies back to real values, or undoes masking.
- **Custom Dictionary:** Define your own sensitive terms to be detected and masked.
- **Activity History:** Local summary of detection and masking events (counts and types only; raw secrets are never logged).
- **Claude MCP Server:** Built-in MCP server allowing Claude Code and Claude Desktop to read masked files, write restored files to disk, copy restored text to the clipboard, and manage custom terms without ever seeing raw secrets.

## Requirements

- Windows 10 or Windows 11
- Python 3.12+

## Running from Source

```powershell
python -m pip install -r requirements.txt
python -m pasteguard.main
```

## Running Tests

```powershell
python -m pip install -r requirements-dev.txt
pytest -q
```

## MCP Server (Claude Code / Claude Desktop)

Start the MCP server with one or more shared root folders (`--kok`):

```powershell
python mcp_baslat.py --kok C:\path\to\project
```

Example Claude Desktop configuration (`%APPDATA%\Claude\claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "cloakpaste": {
      "command": "python",
      "args": ["C:\\path\\to\\CloakPaste\\mcp_baslat.py", "--kok", "C:\\path\\to\\project"]
    }
  }
}
```

## License

MIT License — Copyright (c) 2026 Rasim Serif Balkan / Gelkansoft. See [LICENSE](LICENSE) for details.
