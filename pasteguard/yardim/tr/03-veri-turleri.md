# Hangi verileri yakalar, bir türü nasıl kapatırım?

| Tür | Örnek biçim |
|---|---|
| Özel anahtar | `-----BEGIN PRIVATE KEY-----` |
| API anahtarı | `sk-proj-…`, `AKIA…`, `ghp_…`, `AIza…` |
| Erişim belirteci | `eyJhbGciOi….eyJzdWIi….imza` (JWT) |
| Parola / gizli değer | `password = "…"`, `DB_SIFRE=…` |
| IBAN | `TR33 0006 1005 1978 6457 8413 26` |
| Kredi kartı | `4111 1111 1111 1111` |
| TC kimlik no | 11 hane |
| E-posta | `ad.soyad@firma.com.tr` |
| Özel terim (Pro) | Özel sözlüğe yazdığınız terimler |

Kart numarası, TC kimlik no ve IBAN **sağlama hanesinden** geçmeden uyarı vermez; sipariş numarası ya da telefon gibi
rastgele sayılar yanlış alarm üretmez.

## Bir türü nasıl kapatırım?

**Ayarlar → Algılama** sayfasında her türün yanında bir anahtar vardır. Kapattığınız tür için uyarı çıkmaz. Ücretsiz
sürümde de bütün türler açılıp kapatılabilir.
