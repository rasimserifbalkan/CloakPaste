"""Known FAKE sensitive values. Checksums pass, but none belongs to a real person or account.

Keys are built by concatenation so secret scanners do not flag this file.
Each positive is (text, type, exact value that must be found).
"""

_A36 = "0123456789abcdefghijklmnopqrstuvwxyz"

POZITIF = [
    # Payment cards: issuer test numbers (Stripe / Visa test card lists).
    ("Kart: 4111111111111111 son kullanma 12/29", "kredi_karti", "4111111111111111"),
    ("kart no 4111 1111 1111 1111 cvv 123", "kredi_karti", "4111 1111 1111 1111"),
    ("MC 5555-5555-5555-4444", "kredi_karti", "5555-5555-5555-4444"),
    ("amex 378282246310005.", "kredi_karti", "378282246310005"),
    ("4111 1111 1111 1111 12", "kredi_karti", "4111 1111 1111 1111"),
    # TCKN: 10000000146 is the widely used test number (valid checksum).
    ("Müşteri TCKN: 10000000146", "tckn", "10000000146"),
    ("tc=10000000146;", "tckn", "10000000146"),
    # IBAN: registry example values.
    ("IBAN TR33 0006 1005 1978 6457 8413 26 TL hesabı", "iban", "TR33 0006 1005 1978 6457 8413 26"),
    ("TR330006100519786457841326", "iban", "TR330006100519786457841326"),
    ("DE89370400440532013000 numaralı", "iban", "DE89370400440532013000"),
    ("GB82 WEST 1234 5698 7654 32", "iban", "GB82 WEST 1234 5698 7654 32"),
    # E-mail
    ("iletişim: ahmet.yilmaz@firma.com.tr adresine", "eposta", "ahmet.yilmaz@firma.com.tr"),
    ("<a.b+tag@sub.musteri.io>", "eposta", "a.b+tag@sub.musteri.io"),
    # API keys (format-only fakes)
    ("aws_key AKIA" + "IOSFODNN7EXAMPLE here", "api_anahtari", "AKIA" + "IOSFODNN7EXAMPLE"),
    ("token ghp_" + _A36, "api_anahtari", "ghp_" + _A36),
    ("OPENAI sk-proj-" + _A36 + "ABCD", "api_anahtari", "sk-proj-" + _A36 + "ABCD"),
    ("key: sk-ant-api03-" + _A36 * 2 + "-AA", "api_anahtari", "sk-ant-api03-" + _A36 * 2 + "-AA"),
    ("xoxb-" + "1234567890-abcdefghijKL", "api_anahtari", "xoxb-" + "1234567890-abcdefghijKL"),
    ("maps AIza" + "SyA1234567890abcdefghijklmnopqrstuv", "api_anahtari", "AIza" + "SyA1234567890abcdefghijklmnopqrstuv"),
    ("sk_" + "live_" + "4eC39HqLyjWDarjtT1zdp7dc", "api_anahtari", "sk_" + "live_" + "4eC39HqLyjWDarjtT1zdp7dc"),
    # Private key block
    ("x\n-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA0Z3VS5JJcds3\nabcDEF==\n-----END RSA PRIVATE KEY-----\ny",
     "ozel_anahtar",
     "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA0Z3VS5JJcds3\nabcDEF==\n-----END RSA PRIVATE KEY-----"),
    ("-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC",
     "ozel_anahtar", "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC"),
    # JWT (jwt.io sample)
    ("Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0."
     "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
     "token",
     "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0."
     "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"),
    # Secret assignments: only the value is found
    ('password = "Hunter2!x"', "gizli", "Hunter2!x"),
    ("DB_PASSWORD=s3cr3tP4ss", "gizli", "s3cr3tP4ss"),
    ("api_key: 9f8e7d6c5b4a3210", "gizli", "9f8e7d6c5b4a3210"),
    ("şifre: 'Kedi.2024!'", "gizli", "Kedi.2024!"),
]

NEGATIF = [
    "4111111111111112",                               # Luhn fails
    "Sipariş no: 1234567890123456",                   # Luhn fails
    "0000 0000 0000 0000",                            # all same digit
    "ISBN 978-3-16-148410-0",                         # unknown issuer prefix
    "12345678901",                                    # TCKN checksum fails
    "Tel: 05321234567",                               # leading zero, not TCKN
    "+90 532 123 45 67",
    "UUID 550e8400-e29b-41d4-a716-446655440000",
    "sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "commit 9fceb02d0ae598e95dc970b74767f19372d61af8",
    "TR330006100519786457841327",                     # IBAN check digits wrong
    "TR3300061005197864578413",                       # IBAN too short
    "user@example.com ve info@mail.example",
    "git clone git@github.com:user/repo.git",
    'password = os.environ["DB_PASS"]',
    'password: "your_password_here"',
    "token = get_token()",
    "password = config.db_password",
    "api_key: ${API_KEY}",
    "pip install scikit-learn && risk-assessment-framework",
    "2026-09-26 15:46:00 v1.2.3 192.168.1.10",
    "Hesap bakiyesi 1.234.567,89 TL",
]

NEGATIF += [
    "mypassword=s3cr3tP4ss",                          # keyword glued to a letter
    "xsk-ant-" + _A36,                                # prefix inside a longer word
]
