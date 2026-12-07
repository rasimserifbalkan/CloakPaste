# How do I connect CloakPaste to Claude? (Pro)

CloakPaste can connect to Claude Desktop or Claude Code as an **MCP server**. While connected, Claude reads a file that
may hold secrets (`.env`, configuration, logs) **masked**, edits it with the placeholders, and CloakPaste writes the file
to disk **with the real values**. Claude never sees the secret.

## Tools

| Tool | What it does |
|---|---|
| `read_file_masked` | Reads a file with its values masked |
| `write_file_restored` | Writes the edited text to disk with the real values |
| `scan_text`, `mask_text` | Scans / masks text |
| `copy_restored_to_clipboard` | Puts the text with real values on the clipboard (without showing it to Claude) |
| `add_custom_terms`, `enable_detection_types` | Increase protection (add terms, turn types on); there is no tool that lowers it |
| `get_protection_status`, `get_activity_summary` | Status and summary |

## Setup

In Claude Desktop, open `claude_desktop_config.json` with **Settings → Developer → Edit Config** and add CloakPaste;
give the folder Claude may use with `--kok`:

```
"cloakpaste": {
  "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\CloakPaste\\CloakPaste.exe",
  "args": ["--mcp", "--kok", "C:\\Projects\\my-project"]
}
```

**In the Microsoft Store version** the program folder cannot be opened from outside; use the short name as the
command:

```
"cloakpaste": {
  "command": "cloakpaste.exe",
  "args": ["--mcp", "--kok", "C:\\Projects\\my-project"]
}
```

Installing or removing CloakPaste **never touches** Claude's configuration; you make this setting yourself. File
access is limited to the folders you pass with `--kok`.
