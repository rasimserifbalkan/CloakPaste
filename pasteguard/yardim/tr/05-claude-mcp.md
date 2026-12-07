# CloakPaste'i Claude'a nasıl bağlarım? (Pro)

CloakPaste bir **MCP sunucusu** olarak Claude Desktop'a ya da Claude Code'a bağlanabilir. Bağlıyken Claude, sır
içerebilecek bir dosyayı (`.env`, yapılandırma, log) **maskelenmiş** okur, yer tutucularla düzenler; CloakPaste dosyayı
diske **gerçek değerlerle** yazar. Claude sırrı hiç görmez.

## Araçlar

| Araç | Ne yapar |
|---|---|
| `read_file_masked` | Dosyayı değerleri maskelenmiş okur |
| `write_file_restored` | Düzenlenmiş metni gerçek değerlerle diske yazar |
| `scan_text`, `mask_text` | Metni tarar / maskeler |
| `copy_restored_to_clipboard` | Gerçek değerli metni panoya koyar (Claude'a göstermez) |
| `add_custom_terms`, `enable_detection_types` | Korumayı artırır (terim ekler, tür açar); azaltan araç yoktur |
| `get_protection_status`, `get_activity_summary` | Durum ve özet |

## Kurulum

Claude Desktop'ta **Ayarlar → Geliştirici → Yapılandırmayı düzenle** ile açılan `claude_desktop_config.json` dosyasına
CloakPaste'i ekleyin; `--kok` ile Claude'un erişebileceği klasörü verin:

```
"cloakpaste": {
  "command": "C:\\Users\\<siz>\\AppData\\Local\\Programs\\CloakPaste\\CloakPaste.exe",
  "args": ["--mcp", "--kok", "C:\\Projeler\\benim-projem"]
}
```

**Microsoft Store sürümünde** program klasörü dışarıdan açılamaz; komut olarak kısa adı yazın:

```
"cloakpaste": {
  "command": "cloakpaste.exe",
  "args": ["--mcp", "--kok", "C:\\Projeler\\benim-projem"]
}
```

CloakPaste kurulurken ya da kaldırılırken Claude'un yapılandırmasına **dokunmaz**; bu ayarı siz yaparsınız.
Dosya erişimi yalnız `--kok` ile verdiğiniz klasörlerin içindedir.
