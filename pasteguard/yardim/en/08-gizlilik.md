# Where does my data stay, and what is sent?

**Scanning happens entirely on this computer.** The free edition never connects to the internet. There is no telemetry,
usage tracking, crash reporting or advertising.

## Kept on this computer (`%LOCALAPPDATA%\CloakPaste`)

| File | Contents |
|---|---|
| `ayarlar.json` | Your settings and custom terms |
| `olaylar.jsonl` | Activity history (Pro): event type, app, per-type counts. No values |
| `lisans.json` | License key and activation certificate (Pro) |
| `uygulama.log`, `mcp.log` | Technical log: event types and counts. Clipboard content is never written |

The masking map (placeholder → real value) lives in memory only and is never written to disk.

## Sent

Only when activating Pro and at the monthly renewal, to `gelkansoft.com`: the license key, the product name and a one-way
digest of the computer. Payment goes through Paddle; card details never reach us.

When you uninstall, you are asked whether to delete this folder (default: no).
