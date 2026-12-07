# What does it detect, and how do I turn a type off?

| Type | Example format |
|---|---|
| Private key | `-----BEGIN PRIVATE KEY-----` |
| API key | `sk-proj-…`, `AKIA…`, `ghp_…`, `AIza…` |
| Access token | `eyJhbGciOi….eyJzdWIi….sig` (JWT) |
| Password / secret | `password = "…"`, `DB_PASSWORD=…` |
| IBAN | `TR33 0006 1005 1978 6457 8413 26` |
| Payment card | `4111 1111 1111 1111` |
| Turkish ID no | 11 digits |
| Email | `name.surname@company.com` |
| Custom term (Pro) | Terms you add to your custom list |

Card numbers, Turkish ID numbers and IBANs only raise an alert when their **check digits** are right, so order numbers
or phone numbers do not cause false alarms.

## How do I turn a type off?

On **Settings → Detection** every type has a switch. No alert appears for a type you turn off. This works in the free
edition too.
