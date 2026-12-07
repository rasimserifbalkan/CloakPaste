# Uyarı kartıyla ne yapabilirim?

Uyarı kartı panoda kaç hassas değer bulunduğunu ve türlerini gösterir. Değerlerin kendisi kartta **gösterilmez**.

| Düğme | Ne yapar |
|---|---|
| **Maskele** (Pro) | Panodaki metinde hassas değerleri `[EMAIL_1]`, `[IBAN_1]` gibi yer tutucularla değiştirir. Artık yapıştırdığınızda AI gerçek değeri görmez. |
| **Geri al** (Pro) | Maskelemeden hemen sonra panoyu eski haline döndürür. |
| **Yoksay** | Kartı kapatır; pano olduğu gibi kalır. |

Ücretsiz sürümde **Maskele** yerine **Pro ile maskele** yazar; tıklayınca bu özelliği anlatan küçük bir pencere açılır (**Pro'yu al** siteyi tarayıcıda açar, program içinde ödeme alınmaz).

## AI'ın cevabındaki yer tutucuları nasıl geri çeviririm? (Pro)

1. AI'ın cevabını kopyalayın (içinde `[EMAIL_1]` gibi yer tutucular olur).
2. Tepsi simgesine sağ tıklayıp **Panodaki yanıtı geri çöz**'ü seçin (ya da ana pencerede **Araçlar → Panodaki yanıtı geri çöz**).
3. Pano, yer tutucuların yerine gerçek değerleri koyar; artık kendi belgenize yapıştırabilirsiniz.

Eşleme (hangi yer tutucu hangi değer) **yalnız bellekte** tutulur; diske yazılmaz. CloakPaste kapanınca ya da tepsi
menüsündeki **Maskeleme eşlemesini unut** ile silinir.

## Sınırlar

- Yalnız panodaki **metin** taranır; sürükle-bırak, dosya yükleme ve elle yazma kapsam dışıdır.
- Windows pano geçmişi (Win+V) açıksa, kopyaladığınız değer maskelemeden önce oraya da düşmüştür.
