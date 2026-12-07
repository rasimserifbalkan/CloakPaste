# Verilerim nerede kalıyor, ne gönderiliyor?

**Tarama tamamen bu bilgisayarda yapılır.** Ücretsiz sürüm internete hiç bağlanmaz. Telemetri, kullanım takibi,
çökme raporu, reklam yoktur.

## Bu bilgisayarda tutulanlar (`%LOCALAPPDATA%\CloakPaste`)

| Dosya | İçerik |
|---|---|
| `ayarlar.json` | Ayarlarınız ve özel sözlük terimleri |
| `olaylar.jsonl` | Olay geçmişi (Pro): olay türü, uygulama, tür sayıları. Değer yok |
| `lisans.json` | Lisans anahtarı ve etkinleştirme belgesi (Pro) |
| `uygulama.log`, `mcp.log` | Teknik log: olay türleri ve sayılar. Pano içeriği hiç yazılmaz |

Maskeleme eşlemesi (yer tutucu → gerçek değer) yalnız bellektedir, diske yazılmaz.

## Gönderilen

Yalnız Pro etkinleştirme ve ayda bir yenilemede `gelkansoft.com`'a: lisans anahtarı, ürün adı ve bilgisayarın tek yönlü
özeti. Ödeme Paddle üzerinden yapılır; kart bilgisi bize gelmez.

Program kaldırılırken bu klasörü silmek isteyip istemediğiniz sorulur (varsayılan: hayır).
