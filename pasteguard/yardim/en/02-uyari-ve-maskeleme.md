# What can I do with the alert card?

The alert card shows how many sensitive values are on the clipboard and of which types. The values themselves are
**never shown** on the card.

| Button | What it does |
|---|---|
| **Mask** (Pro) | Replaces the sensitive values in the clipboard text with placeholders such as `[EMAIL_1]`, `[IBAN_1]`. When you paste, the AI never sees the real value. |
| **Undo** (Pro) | Right after masking, puts the original clipboard back. |
| **Ignore** | Closes the card; the clipboard stays as it is. |

In the free edition the card says **Mask with Pro** instead; clicking it opens a small panel about the feature (**Get Pro** opens the website in your browser; no payment happens inside the program).

## How do I turn the placeholders in the AI's answer back? (Pro)

1. Copy the AI's answer (it contains placeholders such as `[EMAIL_1]`).
2. Right-click the tray icon and choose **Restore placeholders in clipboard** (or **Tools → Restore placeholders in clipboard** in the main window).
3. The clipboard now holds the real values instead of the placeholders; paste them into your own document.

The mapping (which placeholder stands for which value) lives **in memory only**; it is never written to disk. It is
cleared when CloakPaste exits or with **Forget masking map** in the tray menu.

## Limits

- Only **text** on the clipboard is scanned; drag and drop, file uploads and typing are out of scope.
- If Windows clipboard history (Win+V) is on, the value you copied was stored there before it could be masked.
