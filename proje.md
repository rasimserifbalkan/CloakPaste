# CloakPaste: AI sohbetlerine yapıştırılan hassas veriyi yakalayan masaüstü aracı

> Fikir ve pazar belgesi (`proje-baslama-talimatlari.md` §2). **Şartname değildir.** Rakamlar kaynaklıdır; kaynağı
> birincil olarak doğrulanmamış rakam ürüne, siteye, README'ye girmez. Son güncelleme 2026-09-27.

## 1. Problem

Çalışanlar ve serbest çalışanlar hata mesajını, kodu, müşteri e-postasını ChatGPT/Claude/Gemini/Copilot'a yapıştırırken
içindeki API anahtarını, kart ve kimlik numarasını, IBAN'ı, müşteri e-postasını da farkında olmadan gönderiyor.
Kurumsal DLP bunu yakalar ama KOBİ ve bireyler için yoktur.

## 2. Hedef kullanıcı

Ajanslar, yazılım evleri, muhasebe/hukuk büroları, KVKK/GDPR kaygısı olan KOBİ'ler ve serbest çalışanlar; Windows
masaüstünde AI sohbeti kullanan güç kullanıcı. Kanallar (fikir): LinkedIn içerikleri, r/cybersecurity, r/sysadmin,
KVKK danışmanları.

## 3. Neden şimdi, neden biz

Kurumsal çözümler satış ekibi ister ve fiyat açıklamaz; bireysel araçlar tarayıcı eklentisidir, çoğu yalnız ChatGPT'de
çalışır ve ücretsizleri sayısal olarak sınırlıdır. PasteGuard'ın farkı: masaüstü (tarayıcı + masaüstü AI uygulamaları),
Türkçe veri türleri sağlama toplamıyla (TCKN, IBAN), Claude MCP entegrasyonu, tamamen yerel, tek seferlik ödeme.

## 4. Rakipler (kaynaklı, 2026-09-27)

| Ürün | Tür | Ücretsiz | Ücretli | Kaynak |
|---|---|---|---|---|
| PII Scrubber | Chrome eklentisi | Günde 5 kullanım, 1.000 karakter; 3 gün deneme | 7 USD/ay | [Chrome Web Store](https://chromewebstore.google.com/detail/pii-scrubber-protect-priv/nbfmihgdcjcdhkgkaajgbjpodmpdiigo) |
| Caviard.ai | Chrome eklentisi, yerel | Belge başına 10 değer | 9 USD tek seferlik | [caviard.ai/pricing](https://www.caviard.ai/pricing) |
| PasteGuard (sgasser) | Açık kaynak yerel vekil sunucu + tarayıcı eklentisi | Açık kaynak (Apache 2.0) | — | [github.com/sgasser/pasteguard](https://github.com/sgasser/pasteguard), [pasteguard.com](https://pasteguard.com/) |
| Nightfall AI | Kurumsal | 7 gün deneme | "Contact sales" | [nightfall.ai/pricing](https://www.nightfall.ai/pricing) |
| Harmonic Security | Kurumsal | Yok | Fiyat yok | [harmonic.security/pricing](https://www.harmonic.security/pricing) |

Ayrıntı ve değerlendirilip elenenler: `gelkansoft.com/urunler/PasteGuard/11-satis-ve-fiyat.md`.

## 5. Teknik riskler ve deneyler (ölçülmüş)

| Risk | Deney / sonuç |
|---|---|
| Tarayıcıda hangi sekme? Başlık ChatGPT sohbetini tanımıyor | UI Automation ile adres çubuğu: Chrome ve Edge'de okunuyor (17-134 ms); Firefox doğrulanmadı |
| Masaüstü AI uygulamaları | Claude Desktop süreç adı + klasör doğrulandı (`claude.exe` Claude Code CLI ile çakışıyor → klasör şartı); ChatGPT/Copilot masaüstü Store'suz makinede doğrulanamadı |
| Regex performansı | 1 MB: ~740 ms; `\b` önekli desen 200× yavaş, 500 terim sözlük regex 9,2 sn → `str.find` 0,41 sn |
| Yapıştırmayı engelleme | Düşük seviyeli klavye kancası gerekir (antivirüs keylogger sayar) → engelleme yok, yalnız uyarı |
| Derleme | Nuitka `--include-windows-runtime-dlls=yes` exe'yi çökertti; duman testi hatta |

## 6. Yasal notlar

- Bileşenler: PySide6/Qt (LGPL-3.0, dinamik DLL), comtypes (MIT), mcp SDK ve bağımlılıkları (MIT/BSD/Apache), Fluent UI
  System Icons (MIT). GPL bileşen yok. Liste: `site-bilgileri/yasal/third-party-en.md`.
- Kişisel veri: pano içeriği yalnız bellekte ve bu bilgisayarda işlenir; hiçbir yere gönderilmez, diske yazılmaz. Pro
  etkinleştirmede anahtar + makine özeti (`sha256`, ham GUID değil) gönderilir; gizlilik metninde yazılı.

## 7. Ad ve kimlikler — **karar 2026-09-29: CloakPaste**

Kullanıcı kararı (yazılım müdürü aracılığıyla): ad **CloakPaste**, site kodu `cloakpaste`, anahtar ön eki `CP`, ürün
kodu 3 ve kurulum AppId'si aynı. Kontroller: `cloakpaste.com`/`.app`/`.net` RDAP 404 (kayıtlı değil, müdürün sorgusu),
DNS NXDOMAIN, GitHub 0 repo, Firefox eklentisi yok, web aramasında aynı adlı yazılım yok (alt ajan araştırması,
2026-09-29). Yapılmayanlar: whois, Microsoft Store araması, TÜRKPATENT/EUIPO/USPTO tescil sorgusu. Değerlendirilen
diğer adaylar: SealPaste, ShadePaste, ClipMute, SealClip; elenenler (aynı nişte kullanımda) ClipVeil, VeilClip,
ScrubPaste, PasteMask, CloakClip ve .com'u alınmış ClipShield, SafePaste vb.

Aşağıdaki tablo ve arama eski aday ad içindir (tarihçe).

### 7a. Eski aday ad PasteGuard (2026-09-27) — marka kontrolü olumsuz

| Kimlik | Aday | Durum |
|---|---|---|
| Ad | PasteGuard | **Çakışma var** (aşağıda) |
| Site kodu | `pasteguard` | Sunucuya ve siteye **kaydedilmedi** |
| Ürün kodu | `3` | `lisans-standardi.md` §3'te; sunucu ürünü tanımıyor |
| Anahtar ön eki | `PG` | aynı |

**Ön marka araması (web, 2026-09-27):** aynı adla aynı işi yapan en az üç ürün var:
[sgasser/pasteguard](https://github.com/sgasser/pasteguard) (açık kaynak, 756 yıldız, `pasteguard.com` alan adı, AI'ya
giden veriyi maskeleyen yerel vekil + tarayıcı eklentisi),
[Chrome Web Store: "PasteGuard — Protects accidental leaks"](https://chromewebstore.google.com/detail/pasteguard-%E2%80%94-protects-acc/edbekaihacoogaofcdpeoaaeoiiklmbp)
(HTSTA, 2026-03-28 güncelleme),
[Edge eklentisi "PasteGuard — Prevent secret leakage"](https://microsoftedge.microsoft.com/addons/detail/emabjhhnnfnomaoiejgbobpjlmkbpegm)
ve bir Firefox eklentisi. Tescil bulunmadı ama bu yalnız web araması; TÜRKPATENT, EUIPO ve USPTO (sınıf 9) resmî
sorguları yapılmadı. **Sonuç:** ad ve kimlikler sunucuya/siteye kaydedilmeden önce kullanıcı ad kararını verir
(yeni ad → yeni site kodu ve ön ek; ürün kodu 3 korunabilir). Kararı bekler.

## 8. Kaba fiyat aralığı

Kişisel 29 USD tek seferlik önerisi (rakipler 7 USD/ay ile 9 USD tek seferlik arası, kurumsallar fiyatsız); ekip paketi
tek seferlik (K1 = B), boy ve fiyat kararı kullanıcıda. Kesin karar `satis/surumler.md`'ye onaydan sonra.

## Ek: ilk fikir notu (2026-09-26, değiştirilmeden)

Aşağıdaki rakamlar **birincil kaynaktan doğrulanmadı**; hiçbir yerde kullanılmaz.

- **Talep kanıtı:** LayerX'in "Enterprise AI and SaaS Data Security Report 2025" raporuna göre çalışanların %77'si GenAI'ye veri yapıştırıyor ve bunların %82'si kişisel hesaplardan geliyor. Cyberhaven'ın 7 milyon çalışanlık "2025 AI Adoption and Risk Report" analizinde AI araçlarına giren kurumsal verinin %34.8'i hassas; bu oran bir yıl önce %27.4, iki yıl önce %10.7'ydi. The Register'ın 6 Nisan 2023 tarihli haberine göre Samsung, üç ayrı sızıntının ardından acil önlem olarak ChatGPT'ye soru başına yükleme kapasitesini 1024 byte ile sınırladı.
- **Neden alternatif yok:** Mevcut çözümler kurumsal DLP ve tarayıcı güvenlik platformları (LayerX, Cyberhaven, Harmonic). Bunlar satış ekibi ister, pahalıdır ve KOBİ ya da freelancer'a hitap etmez. Bireysel/KOBİ ölçeğinde "kur ve çalışsın" bir masaüstü aracı neredeyse yok.
- **Free vs Pro:** Free'de temel desenler var (API key, kredi kartı, e-posta) ve sadece uyarı veriyor. Pro'da özel regex/sözlük (müşteri listesi, proje kod adları), otomatik maskeleme ve geri çözme (yanıt gelince placeholder'ları gerçek değerlere döndürme), olay logu ve politika dosyası var. Takım sürümünde merkezi politika + rapor. Fiyat $29 tek seferlik kişisel; takım $6/kullanıcı/ay.
- **Teknik yaklaşım (orijinal öneri):** AddClipboardFormatListener ile pano izleme, GetForegroundWindow + süreç adı/pencere başlığı (tarayıcıda UI Automation ile aktif URL) ile hedef tespiti. Yerel regex + Presidio benzeri kurallar, isteğe bağlı küçük yerel NER modeli (ONNX Runtime). WPF tray uygulaması. Zorluk orta.
  - **Karar:** WPF yerine Python + PySide6 (buluttemizleme ile aynı stack); Win32 çağrıları `ctypes` ile.
- **Rekabet:** Düşük (masaüstü KOBİ segmentinde). *(2026-09-27 notu: aynı adla açık kaynak ve eklenti rakipleri bulundu, §7.)*
