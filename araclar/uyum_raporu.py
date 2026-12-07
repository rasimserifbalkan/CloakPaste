"""uyum-raporu.md: the shared compliance checklist (koruma/uyum-kontrol-listesi.md, copied as is) with two
columns added per row - Durum (tamam / eksik / uygulanmaz) and Kanıt. The statuses below are this
product's; the rows come from the checklist file, so a new checklist version shows missing rows as
"(doldurulmadı)" instead of silently dropping them.

    python araclar/uyum_raporu.py
"""

import re
import sys
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
LISTE = Path(r"D:\Projects\gelkansoft.com\koruma\uyum-kontrol-listesi.md")
CIKTI = KOK / "uyum-raporu.md"

T, E, U = "tamam", "eksik", "uygulanmaz"
D = {
    # U-ILK
    "U-ILK-01": (T, "Kararlar kaynağa bakılarak ya da sorularak alındı: tasks/todo.md planları, müdüre karar soruları (ad, fiyat, 1.0.0), proje.md §7"),
    "U-ILK-02": (T, "CLAUDE.md 'Kuralların bağlayıcılığı' + [M]/[S] etiketleri (CLAUDE.taslak.md'den); raporlarda ihlal ilk satırda (ad çakışması, pano kazası)"),
    "U-ILK-03": (T, "Kodda abonelik/deneme yok: ozellikler.py tek tablo, satis.py tek seferlik fiyat; grep 'trial|abonelik' 0"),
    "U-ILK-04": (T, "satis/surumler.md Karar 1: 'bütün 1.x güncellemeleri'; lisans kodunda sürüm sınırı yok (ortak istemci)"),
    "U-ILK-05": (T, "Lisanssız: tespit+uyarı+hedef+ayarlar açık (Ozellik ücretsiz 4 satır); hesap/kayıt ekranı yok; test_lisans_akisi Ücretsiz senaryosu"),
    "U-ILK-06": (T, "durum_hesapla her durumda Pro'yu kapatır, ücretsiz kapı acik_mi(...,False) açık; test_lisans_akisi (sunucu yok, iade), test_lisans_istemcisi (bozuk belge, bütünlük bozuk)"),
    "U-ILK-07": (T, "Site kiti tablosu = ozellikler.py (tests/test_site_kiti.py 6/6); ekip paketi satılamadığı için 'yakında', programda gizli (satis.EKIP_SATISTA=False)"),
    "U-ILK-08": (T, "Ağ yalnız lisans_istemcisi/etkinlestirme.py (urllib); requirements: PySide6, comtypes, mcp; telemetri/SDK yok (grep)"),
    "U-ILK-09": (T, "Site metni 'Dürüstlük notu' (engellemez, yalnız pano, MCP güvenlik duvarı değil); istatistik yok (test_site_kiti)"),
    "U-ILK-10": (T, "Program ödeme almaz; 'Pro'yu al' siteyi açar (baglantilar.adres('satin_al')). Paddle tarafı gelkansoft'ta"),
    "U-ILK-11": (T, "koruma/istemci 1.0.0 değiştirilmeden; test_istemci --klasor 59/59; tests/test_ortak_vektorler.py"),
    "U-ILK-12": (T, "Bağlantılar yalnız gelkansoft.com/cloakpaste/ ve /tr/cloakpaste/ (baglantilar.py, test_ozellikler)"),
    "U-ILK-13": (T, "gelkansoft.com'a yalnız urunler/PasteGuard/ belgeleri yazıldı (klasör adı §14.2'ye göre değişecek: kullanıcı kararı)"),
    # U-REPO
    "U-REPO-01": (T, "Kökte CLAUDE.md, proje.md, lisansvekoruma.md, README.md, pyproject.toml, requirements.txt, requirements-dev.txt"),
    "U-REPO-02": (T, "pasteguard/: cekirdek/, sistem/, arayuz/, lisans_istemcisi/, ozellikler.py, gunluk.py, yollar.py, diller/, yardim/"),
    "U-REPO-03": (T, "pasteguard/__init__.py SURUM='1.0.0'; pyproject attr, derle.py import (tests/test_ozellikler.py::test_surum_tek_yerden)"),
    "U-REPO-04": (T, "cekirdek/ PySide6/winreg/urllib import etmez (grep 0); ctypes/winreg yalnız sistem/"),
    "U-REPO-05": (T, "diller/tr.json + en.json, ceviri.D(); tests/test_ceviri.py"),
    "U-REPO-06": (T, "yollar.veri_dizini(); log ve lisans yolu oradan (gunluk.kur, urun_ayari.LISANS_DOSYASI)"),
    "U-REPO-07": (T, "gunluk.py RotatingFileHandler 1 MB × 3; tray ve MCP kullanır; test_gunluge_deger_yazilmaz"),
    "U-REPO-08": (T, "pasteguard/yardim/tr, en: 10 konu + yenilikler.md"),
    "U-REPO-09": (T, "araclar/derle.py, imzala.py, kurulum.iss (+ gelkansoft.iss ortak şablon)"),
    "U-REPO-10": (T, "satis/surumler.md Karar 1 (2026-09-29): tablo, 19,99 USD, lansman 14,99, ekip 59, net hesap, rakip kaynakları"),
    "U-REPO-11": (T, "site-bilgileri/: metinler TR/EN, yasal, gorseller/{sayfalar,vitrin,lisans} + simge.svg"),
    "U-REPO-12": (T, "tasks/todo.md (tarihli planlar+sonuçlar), tasks/lessons.md (17+ satır)"),
    "U-REPO-13": (T, "Repo git değil; hiç git init/commit/push yapılmadı"),
    "U-REPO-14": (T, "Ana pencere + tepsi + Hakkında + Ayarlar mevcut; pytest temiz (sayı raporda)"),
    # U-TEK
    "U-TEK-01": (T, "requirements.txt PySide6>=6.8; Python 3.14.7"),
    "U-TEK-02": (T, "ayarlar.json + olaylar.jsonl (stdlib json); veritabanı bağımlılığı yok"),
    "U-TEK-03": (T, "Lisans imzası saf Python ed25519.py (ortak); cryptography yalnız mcp SDK'nın bağımlılığı, lisans kodu kullanmaz"),
    "U-TEK-04": (T, "etkinlestirme.py urllib, 10 sn zaman aşımı, sistem vekili/sertifika deposu (ortak istemci)"),
    "U-TEK-05": (T, "derle.py Nuitka --standalone; sys.frozen/_MEIPASS grep 0 (yalnız açıklama yorumları)"),
    "U-TEK-06": (T, "araclar/kurulum.iss + ortak gelkansoft.iss (Inno Setup 7.1)"),
    "U-TEK-07": (T, "ArchitecturesAllowed=x64compatible, MinVersion=10.0 (şablon); site: 'Windows 10 ya da 11, 64 bit'"),
    "U-TEK-08": (T, "Sapma yok: WPF önerisi yerine standart yığın (proje.md ek not)"),
    "U-TEK-09": (U, "Çekirdek sürücü yok"),
    "U-TEK-10": (T, "Tespit ölçüldü (1 MB ~740 ms; \\b 473→2 ms; sözlük 9,2→0,41 sn) — urunler/PasteGuard/09"),
    "U-TEK-11": (U, "Electron/.NET seçilmedi"),
    "U-TEK-12": (T, "comtypes ve mcp kullanıcı onayıyla (2026-09-26, todo); yeni bağımlılık eklenmedi"),
    "U-TEK-13": (T, "site-bilgileri/yasal/third-party-en.md (39 dağıtım + Fluent), LGPL Qt ayrı DLL; GPL bileşen yok"),
    "U-TEK-14": (T, "Harici CDN/font/çevrimiçi kaynak yok; ağ yalnız lisans"),
    # U-MIM
    "U-MIM-01": (T, "Tespit işçi thread (isci.py), UIA işçi thread (adres_sorgusu.py), lisans ağı _Is QThread 10 sn"),
    "U-MIM-02": (T, "main.py QLockFile + QLocalServer: ikinci başlatma 'goster' gönderir, Denetci.one_getir()"),
    "U-MIM-03": (T, "%LOCALAPPDATA%\\CloakPaste (yollar.py); kurulum kullanici (lowest)"),
    "U-MIM-04": (U, "Klasör adı PasteGuard→CloakPaste yayın öncesi değişti; dağıtılmış kurulum yok, taşınacak veri yok"),
    "U-MIM-05": (T, "Yönetici istenmez (PrivilegesRequired=lowest); site: 'Yönetici yetkisi gerekmez'"),
    "U-MIM-06": (T, "gunluk.py dönen dosya; tests/test_lisans_akisi.py::test_gunluge_deger_yazilmaz + test_mcp mcp.log kontrolü; çökme raporu yok; "
                    "§5.6 kapanış/çökme izi: excepthook (mesajsız), faulthandler → cokme.log, 6 çıkış sebebi (tests/test_kapanis.py, 8 test)"),
    "U-MIM-07": (T, "Boş except yok (grep); bozuk ayarlar .bozuk'a (test_ayarlar), bozuk lisans ücretsize düşer (test_lisans_istemcisi)"),
    "U-MIM-08": (T, "TODO(hack) yok (grep 0)"),
    "U-MIM-09": (U, "Dosya silmez; MCP yazma yalnız --kok içinde ve overwrite açıkça istenince"),
    "U-MIM-10": (T, "SURUM → exe sürüm bilgisi, kurulum (/DSurum), Hakkında; site indirme kaydı gelkansoft'ta"),
    "U-MIM-11": (T, "Ana pencere + tepsi + Lisans/Pro sayfası + Hakkında + Ayarlar: sayfalar/*.png"),
    "U-MIM-12": (T, "Ağ yalnız lisans; otomatik güncelleme denetimi hiç yok"),
    "U-MIM-13": (T, "Kaldırma veriyi sorar (varsayılan Hayır, sessizde silmez); Claude Desktop yapılandırmasına dokunulmaz (sessiz test + elle liste #13)"),
    # U-DIL
    "U-DIL-01": (T, "tests/test_ceviri.py::test_anahtar_kumeleri_esit"),
    "U-DIL-02": (U, "Yalnız tr+en var; ceviri.D() eksik anahtarı İngilizceye düşürür. Başka dil eklenirse fazla anahtar testi eklenecek"),
    "U-DIL-03": (T, "Çeviri silinmedi (yalnız kullanılmayan 3 anahtar kaldırıldı: lisans.pro_bolum/pro_liste/satin_al, yerine Pro sayfası)"),
    "U-DIL-04": (T, "gelkansoft_tema colorSchemeChanged izler + Ayarlar'da tema seçimi; sayfalar/*-light/*-dark"),
    "U-DIL-05": (E, "Klavye: Tab/odak halkası/Enter, Ctrl+1..5 var; kontrast ortak tema testinde. Arapça (RTL) dili yok → RTL kanıtı yok"),
    # U-KUR
    "U-KUR-01": (T, "Nuitka --standalone klasörü + Inno Setup; onefile yok"),
    "U-KUR-02": (T, "derle.py sırası: derle→duman→imza→doğrula→kurcalama→duman→SHA256→kurulum; açık anahtar/derleme anahtarı/SURUM<1.0.0 eksikse reddeder (on_kontrol)"),
    "U-KUR-03": (T, "1.0.2: duman testi imzasız+imzalı tepsi 5/5 açılıp zorlamasız kapanış kodu 0 + boş cokme.log, MCP 9 araç; açılmayan exe imzalanmaz"),
    "U-KUR-04": (T, "Şablon: Başlat menüsü + kaldırıcı; 'Windows ile başlat' isteğe bağlı, varsayılan kapalı (arka plan ürünü)"),
    "U-KUR-05": (T, "P5 1.0.0 sessiz kurulum: Qt DLL'leri ayrı; THIRD-PARTY-LICENSES.md 262649 B, 59 bölüm, Qt ticari metni yok (ortak lisans 1.1.1)"),
    "U-KUR-06": (E, "VirusTotal yapılmadı (API anahtarı / kullanıcı yüklemesi bekliyor); Authenticode yok"),
    "U-KUR-07": (T, "Kullanıcıya kurulum: yönetici gerektiren iş yok (8.3.1 tablosu: PasteGuard/CloakPaste kullanıcıya)"),
    "U-KUR-08": (T, "AppId {{4CBC59B2-E1C2-4E3E-A172-46D3AA6FF511} ilk yazımla aynı (test_ozellikler)"),
    "U-KUR-09": (T, "CloakPaste-Setup-<sürüm>.exe; TR+EN, ShowLanguageDialog=auto; sihirbaz şablondan"),
    "U-KUR-10": (E, "CloseApplications (Restart Manager) şablonda; bu makinede RmGetList asılı, elle test başka makinede (tasks/kurulum-elle-testleri.md #6)"),
    "U-KUR-11": (T, "Sessiz testler 2026-09-27: 0.1.0→0.2.0 yükseltme veri+Run korundu; eski sürüm reddi çıkış 1; sessiz kur/kaldır çalıştı; şablon testi 16/16"),
    "U-KUR-12": (T, "Yan teklif/reklam/veri toplama yok (şablon + ürün makroları)"),
    "U-KUR-13": (T, "Sessiz kaldırma: program klasörü, kısayollar, Run değeri gitti, veri kaldı; soru varsayılan Hayır (şablon)"),
    "U-KUR-14": (U, "Paylaşılan bileşen yok"),
    "U-KUR-15": (T, "Şablon ConfirmUninstall: 'Bu bilgisayardan kaldır'ı kullanın' cümlesi"),
    "U-KUR-16": (T, "araclar/gelkansoft.iss = koruma/kurulum 1.0.1 (bayt bayt, test_ozellikler); kurulum.iss yalnız makro"),
    "U-KUR-17": (E, "Sessiz testler geçti; elle testler (Restart Manager, diyaloglar, UAC yok, Claude Desktop SHA) tasks/kurulum-elle-testleri.md'de bekliyor"),
    # U-UX
    "U-UX-01": (T, "Menü: Dosya(Çıkış Ctrl+Q) · Araçlar(Geri çöz, Duraklat, Ayarlar) · Yardım(Kılavuz F1, SSS, Lisans…, Pro'yu al, log, destek, Hakkında en sonda); erişim tuşları tekrarsız"),
    "U-UX-02": (T, "'…' yalnız 'Lisans…'; kilitli komutlar görünür + 'Pro' işaretli"),
    "U-UX-03": (T, "Tepsi: Aç (kalın, varsayılan) · ürün komutları · Duraklat/Bildirimler/Her uygulamada uyar · Ayarlar, Çıkış; ipucu 'CloakPaste — durum'; animasyon yok"),
    "U-UX-04": (E, "En küçük 760×540 (800×600 içinde); konum/boyut hatırlanır + ekran dışıysa geri gelir. %100/125/200 ölçek görüntüleri yok (yalnız %150)"),
    "U-UX-05": (T, "Durum renkleri yalnız tema belirtecinden; bağlantılar Link rolü; kenar çubuğunda 'Ücretsiz sürüm'/'Pro'"),
    "U-UX-06": (E, "Olaylar boş durum metni var ama düğmesiz; uzun iş yok"),
    "U-UX-07": (T, "Tab sırası, Enter (Dugme.keyPressEvent), Esc (QDialog/popup); standart kısayollar değiştirilmedi, F1 = HelpContents"),
    "U-UX-08": (E, "Anahtarlar AyarSatiri başlığıyla adlı, düğmeler metinle, kilitli sayfa '(Pro, kilitli)'; RTL yok (ar dili yok); ekran okuyucuyla ayrıca denenmedi"),
    "U-UX-09": (T, "'geçersiz' → 'doğru değil'; düğmeler eylem adlı; onay penceresi yok (geri alınamaz iş yok); 'bir daha gösterme' yok"),
    "U-UX-10": (T, "Bildirim yalnız geri çözme sonucu ve sorunlar; Pro/reklam bildirimi yok (tepsi._bildir)"),
    "U-UX-11": (T, "CHM yok; yardim/{tr,en} QTextBrowser, F1 sayfaya göre konu (YARDIM_KONUSU); 10 konu listesi eksiksiz"),
    "U-UX-12": (E, "Yenilikler güncellemeden sonra bir kez (tepsi._ilk_acilis). Sitede çevrimiçi rehber henüz yok (gelkansoft)"),
    "U-UX-13": (T, "Tanıtım 3 adım, atlanabilir, modal değil; ilk adım 'Windows ile başlat'; Pro teklifi yok (sayfalar/12-tanitim)"),
    # U-GOR
    "U-GOR-01": (T, "Ortak gelkansoft_tema 1.1.0 uygula(): Win11 windows11, Win10 Fusion+palet; değişimde yeniden kurulur"),
    "U-GOR-02": (T, "Kodda sabit renk yok (grep); renkler etkin_belirtecler()/palet rolünden"),
    "U-GOR-03": (E, "Boşluklar çoğunlukla 4'ün katı; ana pencerede 3'ten fazla yazı boyutu var (başlık 1,6×, marka 1,15×, durum 1,2×, gövde, 0,95/0,92/0,8× rozetler) — sadeleştirilecek"),
    "U-GOR-04": (T, "Anahtar 140 ms, kart 180 ms (≤200); Windows 'Animasyon efektleri' kapalıysa ikisi de anında (sistem/pencere.animasyonlar_acik, SPI_GETCLIENTAREAANIMATION)"),
    "U-GOR-05": (T, "Belirteç kontrastları ortak tema testinde (≥4,5:1); durum rengi yanında metin/simge"),
    "U-GOR-06": (T, "Ana pencere sol gezinme + sağ içerik + menü; Pro sayfasında tek birincil düğme (Etkinleştir ikincil)"),
    "U-GOR-07": (E, ".ico 16/20/24/32/48/256 (araclar/simge.ico, ortak çerçeve). Uyarı kartı ve tepsi kalkanı QPainter çizimi (Fluent değil)"),
    "U-GOR-08": (T, "Pro rozeti ortak görünüm (vurgu_acik zemin + vurgu_dolgu yazı), kilit simgesi yok"),
    "U-GOR-09": (T, "pasteguard/arayuz/gelkansoft_tema = koruma/tema 1.1.0 (diff birebir), test_tema --klasor 93/93"),
    "U-GOR-10": (E, "Windows 10 × açık/koyu var (sayfalar/); Windows 11 makinesi yok"),
    # U-PRO
    "U-PRO-01": (T, "Pro balonu yalnız tıklamayla (_izinli, 'Ücretsiz sürüm' bağlantısı); kendiliğinden açılan Pro penceresi yok"),
    "U-PRO-02": (T, "Program ödeme almaz; Paddle gömülü değil; 'Pro'yu al' tarayıcıda site"),
    "U-PRO-03": (T, "Kilitli: görünür + 'Pro' rozeti, kilit simgesi yok → ProBalonu (başlık, fayda, [Pro'yu al], 'Nasıl çalışır?'), Esc kapatır; test_lisans_akisi"),
    "U-PRO-04": (T, "https://gelkansoft.com/cloakpaste/#surumler (TR /tr/), izleme parametresi yok (test_pro_al_baglantisi)"),
    "U-PRO-05": (T, "Pro sayfası: '19,99 USD — tek seferlik · 3 bilgisayar · 1.x güncellemeleri' + '14 gün içinde, sebep sorulmadan iade' (sayfalar/07b)"),
    "U-PRO-06": (T, "Kalıcı Pro sütunu/afiş yok; ilk açılış, bildirim, yenilikler Pro teklifi içermez"),
    "U-PRO-07": (T, "Gezinmede tek 'Pro' öğesi; tablo ozellikler.py'den üretilir; Pro olunca 'Lisans' olur, teklif kalkar (test_ucretsizde_pro_ogeleri_gorunur_ve_rozetli)"),
    "U-PRO-08": (T, "Etkinleştirmede bir kez 'Pro etkin — bu bilgisayar x/3' (yenilemede değil); kalıcı banner yok. Site dönüş sayfası gelkansoft'ta"),
    "U-PRO-09": (T, "Yasak kalıp yok: geri sayım yok (lansman bitiş tarihi yazılmadan gösterilmez), önceden işaretli kutu yok, fiyat açık"),
    "U-PRO-10": (T, "Uygulama içi reklam/önerilen uygulama yok"),
    "U-PRO-11": (T, "TR 'siz'; hep 'Pro'yu al'/'Get Pro'; hata metinleri ne oldu + ne yapmalı"),
    "U-PRO-12": (T, "CloakPaste: Cloak+Paste, iki parça, TR/EN aynı okunuş (proje.md §7)"),
    "U-PRO-13": (T, "Hakkında: 'kullanım verisi toplamaz; yalnız Pro etkinleştirmede anahtar ve makine özeti' = etkinlestirme.py gövdesi (3 alan, test_istek_yalniz_uc_alan)"),
    "U-PRO-14": (E, "Erişilebilir ad '(Pro, kilitli)' var; Yüksek Karşıtlık ekran görüntüsü yok"),
    "U-PRO-15": (E, "Rozetler gezinmede sağa hizalı; koyu tema görüntüleri var; yerli diyalog (QMessageBox) koyu temada ayrıca denenmedi"),
    "U-PRO-16": (T, "Simge ortak çerçeveden (araclar/simge.py → site simge.svg ile aynı); görseller gerçek pencere grab()"),
    "U-PRO-17": (T, "Bağlantıda parametre yok; telemetri yok"),
    # U-LIS
    "U-LIS-01": (E, "Sunucu işi (gelkansoft)"),
    "U-LIS-02": (T, "Çevrimdışı imza kontrolü → /v1/etkinlestir → GA-1; 30 günde yenileme, belge süresince Pro (ortak istemci, test_lisans_akisi)"),
    "U-LIS-03": (E, "Sunucu işi (gelkansoft); istemci tarafı iade → Pro kapanır (test_koltuk_dolu_ve_iade)"),
    "U-LIS-04": (T, "Ortak istemci sabitleri (60/30 gün, 3 koltuk sunucudan); sunucu tarafı gelkansoft"),
    "U-LIS-05": (E, "Sunucu işi; istemci CP-1 çözer (test_lisans_istemcisi, sunucu anahtar.uret uyumu)"),
    "U-LIS-06": (E, "Sunucu işi; istemci temizleme ve bölünmüş anahtar testli"),
    "U-LIS-07": (T, "Ortak dosyalar değiştirilmedi (ilk satır sürüm başlığı testi, 59/59)"),
    "U-LIS-08": (T, "Anahtarlar dolu; eksikse derle.on_kontrol reddeder; geliştirici modu derlenmişte yok (duman testi imzasız=butunluk_bozuk, imzalı=ucretsiz birebir)"),
    "U-LIS-09": (T, "Anahtar alanı (temizleme ortak), durumlar (ücretsiz/Pro/bekliyor/süresi doldu/iade/iptal/doğru değil), x/3, kaldır, 'Anahtarımı kaybettim' (lisans/*.png)"),
    "U-LIS-10": (T, "ozellikler.py tek tablo; Pro kapanınca sözlük/olaylar silinmez (salt okunur)"),
    "U-LIS-11": (T, "Gövde yalnız anahtar/urun/makine_ozeti (test_istek_yalniz_uc_alan)"),
    "U-LIS-12": (E, "Ad kontrolünde tescil sorguları yapılmadı; kimlik kaydı gelkansoft'ta (cloakpaste/CP/3)"),
    "U-LIS-13": (E, "İstemci tarafı ortak vektörler 59/59; sunucu tarafı gelkansoft"),
    # U-KOR
    "U-KOR-01": (T, "Nuitka; PyInstaller kalıntısı grep 0"),
    "U-KOR-02": (T, "Bütünlük imzası ortak derleme anahtarı; URUN, ETKINLESTIRME, DERLEME dolu"),
    "U-KOR-03": (E, "[S] dağıtılmış Pro kararı yok: karar bilerek tek yerden (ozellikler.py acik_mi + lisans.durum_hesapla); ürün tasarım belgesi onaylanınca yazılır, yayını durdurmaz (koruma/README.md). Bütünlük kısmı U-YAY-04'te"),
    "U-KOR-04": (T, "Ticari paketleyici yok"),
    "U-KOR-05": (T, "HTTPS + sunucu imzası (GA-1); kendi şifreli protokol yok"),
    "U-KOR-06": (T, "DERLEME[1] a0ee8cbf… ortak anahtar; on_kontrol .pem eşleşmesini sınar"),
    "U-KOR-07": (T, "Repoda özel anahtar yok (grep 'PRIVATE KEY' yalnız test örnekleri/yardım biçim örneği); .pem yalnız %USERPROFILE%\\.gelkansoft"),
    "U-KOR-08": (T, "lisansvekoruma.md + urunler/PasteGuard/07: saat geri alma, MachineGuid, çevrimdışı kaldır, imza kapsamı"),
    "U-KOR-09": (T, "P5 1.0.0: derle → duman → imza → doğrulama → kurcalama → duman → kurulum → SHA256"),
    "U-KOR-10": (E, "Geçerli/kurcalanmış anahtar, başka makine, süresi geçmiş, yamalı exe, ulaşılamıyor, iade testli; 'saati ileri kaçıp düzelen makine' testi yok"),
    # U-DER
    "U-DER-01": (T, "Klasör + Inno; exe yolu GetModuleFileNameW (ölçüldü, bulunan sys.executable hatası)"),
    "U-DER-02": (T, "derleme.derlenmis() '__compiled__' kontrolü"),
    "U-DER-03": (T, "on_kontrol: anahtarlar + .pem eşleşmesi + SURUM>=1.0.0; --deneme ayrı"),
    "U-DER-04": (T, "1.0.2: tepsi 5/5 (açılış + zorlamasız kapanış kodu 0, §8.2 m.3) + MCP initialize/list_tools/get_protection_status"),
    "U-DER-05": (T, "1.0.2: signature verified; tampered copy rejected"),
    "U-DER-06": (E, "SHA256 yazdırılıyor; site indirme kaydı gelkansoft'ta"),
    "U-DER-07": (T, "1.0.2: özel önbellek build/nk, module-cache silindi, 5/5 açılış ve kapanış"),
    "U-DER-08": (T, "Giriş giris.py; claude.exe klasör şartlı (hedef.MASAUSTU)"),
    "U-DER-09": (T, "Kaldırıcı tasklist/find çıkış koduna bakar (şablon); ürün Windows komut çıktısı ayrıştırmıyor"),
    # U-DAG
    "U-DAG-01": (E, "gelkansoft (indirme klasörü)"),
    "U-DAG-02": (T, "Hiçbir sürüm yayınlanmadı; ilk yayın 1.0.0; 0.x yayın kapısında reddedilir"),
    "U-DAG-03": (E, "Yayın sonrası (gelkansoft + ürün)"),
    "U-DAG-04": (E, "VirusTotal bekliyor"),
    "U-DAG-05": (U, "Microsoft Store kararı yok (varsayılan değil)"),
    # U-FIY
    "U-FIY-01": (T, "surumler.md gerekçe sütunu (kural 1, 2, 3)"),
    "U-FIY-02": (T, "Ücretsizden Pro'ya alınan özellik yok (değişiklik geçmişi)"),
    "U-FIY-03": (T, "Pro satırlarının hepsi kodda ve testli; ekip paketi 'yakında'"),
    "U-FIY-04": (T, "Tek seferlik, 1.x (surumler.md)"),
    "U-FIY-05": (T, "Sayısal sınır yok; ayrım özellik bazlı"),
    "U-FIY-06": (T, "Pro kapanınca sözlük/olay dosyası silinmez (pro_ayarla salt okunur)"),
    "U-FIY-07": (T, "Envanter (07) → rakipler (proje.md §4, 11) → taslak → kontrol soruları (11) → onay (Karar 1)"),
    "U-FIY-08": (T, "surumler.md: tablo, fiyat, tarih, gerekçe, rakip kaynakları, değişiklik geçmişi"),
    "U-FIY-09": (T, "Net hesap: 18,49 / 13,74 / 55,55 / 42,24 USD (surumler.md); 19,99 aralık içinde"),
    "U-FIY-10": (T, "14 gün iade; ekip tek seferlik; TR bölgesel fiyat 'ayrı karar, verilmedi'"),
    # U-SIT
    "U-SIT-01": (T, "metinler/urun-tr.md, urun-en.md: başlık, slogan, 3 adım, özellikler, tablo, fiyat, SSS 9, sistem gereksinimi (ölçülmüş 167 MB), değişiklik günlüğü"),
    "U-SIT-02": (T, "gorseller/sayfalar 52, vitrin 12 (gerçek pencere, TR/EN, açık/koyu)"),
    "U-SIT-03": (T, "yasal/privacy-en.md (yerel veri, gönderilen, Paddle)"),
    "U-SIT-04": (T, "yasal/third-party-en.md + kurulumda tam metinler (ortak üretici)"),
    "U-SIT-05": (E, "Yardım metinleri hazır; sitede çevrimiçi rehber gelkansoft'ta"),
    "U-SIT-06": (T, "İstatistik yok (test_site_kiti); dürüstlük notu"),
    "U-SIT-07": (T, "19,99 USD tek seferlik, 14 gün iade, 1.x, 3 bilgisayar (urun-tr/en)"),
    "U-SIT-08": (E, "gelkansoft (sayfa açılıyor)"),
    "U-SIT-09": (E, "gelkansoft"),
    "U-SIT-10": (E, "gelkansoft (Paddle)"),
    "U-SIT-11": (E, "gelkansoft (CP ön eki, koltuk=10 desteği)"),
    "U-SIT-12": (E, "gelkansoft"),
    "U-SIT-13": (E, "gelkansoft"),
    # U-TST
    "U-TST-01": (T, "compileall temiz; pytest 223 passed (2026-10-01, yinelenen 3 dosya silindikten sonra)"),
    "U-TST-02": (T, "test_ceviri (tr/en eşit); başka dil yok"),
    "U-TST-03": (T, "test_lisans_akisi Ücretsiz senaryosu: uyarı çalışır, maskeleme reddedilir, Pro balonu açılır"),
    "U-TST-04": (T, "tests/test_ortak_vektorler.py (59/59)"),
    "U-TST-05": (T, "test_ayarlar (bozuk → .bozuk), test_lisans_istemcisi (bozuk lisans/belge), test_olaylar (bozuk satır)"),
    "U-TST-06": (T, "test_gunluge_deger_yazilmaz (tepsi), test_mcp_senaryo mcp.log kontrolü"),
    "U-TST-07": (T, "P5 1.0.0: duman + imza + kurcalama geçti; kapanış sebepleri gerçek exe'de doğrulandı"),
    "U-TST-08": (T, "Sessiz kur→aç→kaldır, veri duruyor (2026-09-27; 08-derleme.md)"),
    "U-TST-09": (T, "test_mcp_senaryo (gerçek stdio istemcisi), vitrin_goruntusu (gerçek pano akışı)"),
    "U-TST-10": (E, "Yalnız %150, açık/koyu, TR/EN; %100/125/200 ve yalnız-klavye turu kayıtlı değil"),
    "U-TST-11": (T, "Ölçümler yöntem ve makineyle (urunler/PasteGuard/09, 167 MB)"),
    "U-TST-12": (T, "Raporlar kanıtlı; yapılamayanlar 'yapılmadı' diye yazıldı"),
    # U-GUV
    "U-GUV-01": (T, "Repoda sır yok; örnekler sahte (EXAMPLE, .test, 4111…)"),
    "U-GUV-02": (T, "Sır içerebilecek dosya okunmadı/yazdırılmadı (MCP read_file_masked)"),
    "U-GUV-03": (T, "Dosya adlarında sır yok (gelkansoft kökündeki eski dosya adı konusu kullanıcıya bildirildi)"),
    "U-GUV-04": (U, "OAuth yok"),
    "U-GUV-05": (T, "Yalnız ayarlar, sayılar, lisans tutulur; dışarı yalnız lisans"),
    "U-GUV-06": (E, "gelkansoft (sunucu şeması)"),
    "U-GUV-07": (T, "Pano içeriği günlüğe/diske/ağa gitmez: test_gunluge_deger_yazilmaz, test_mcp (yanıt/olay/log), olaylar değer tutmaz (test_olaylar)"),
    "U-GUV-08": (E, "İndirme sayfası gelkansoft'ta"),
    # U-BEL
    "U-BEL-01": (T, "proje.md, lisansvekoruma.md, surumler.md, todo, lessons 2026-09-29; CLAUDE.md'de eski ad (kullanıcı onayı bekliyor)"),
    "U-BEL-02": (E, "urunler/PasteGuard/ 01-14 var, 2026-09-27; bu turun güncellemesi ve klasör adı (CloakPaste-pasteguard) bekliyor"),
    # U-YAY
    "U-YAY-01": (E, "§A'da sunucu/site/Paddle maddeleri açık"),
    "U-YAY-02": (T, "Site tablosu = ozellikler.py, her Pro satırı testli"),
    "U-YAY-03": (E, "api.gelkansoft.com yok (gelkansoft)"),
    "U-YAY-04": (T, "1.0.2 imzalı exe, yeni liste: Nuitka (PyInstaller kalıntısı yok); sunucu 3=cloakpaste/CP; 3 açık anahtar; protokol §5 (son_zaman=v 1.0.1'de); bütünlük derlenmişte açık ve Pro'ya katılıyor (imzasız → butunluk_bozuk); derle→imza→doğrula→SHA256; site metni; 8 test (saat: test_saat_ileri_kacip_duzelince_…)"),
    "U-YAY-05": (E, "VirusTotal + canlıdan indirme bekliyor"),
    "U-YAY-06": (E, "gelkansoft (sandbox)"),
    "U-YAY-07": (T, "Gizlilik/SSS: etkinleştirme, 3 cihaz, gönderilen veri doğru (urun-*.md, privacy-en.md)"),
    "U-YAY-08": (E, "Kullanıcı 'yayınla' demedi"),
}


def main(ek=None):
    d = dict(D)
    d.update(ek or {})
    satirlar = []
    sayac = {}
    for satir in LISTE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| (U-[A-Z]+-\d+) \|", satir)
        if m:
            durum, kanit = d.get(m.group(1), ("(doldurulmadı)", ""))
            sayac[durum] = sayac.get(durum, 0) + 1
            satir = f"{satir} {durum} | {kanit} |"
        elif satir.startswith("| ID |"):
            satir += " Durum | Kanıt |"
        elif re.fullmatch(r"\|(---\|)+", satir):
            satir += "---|---|"
        satirlar.append(satir)
    ust = [f"# CloakPaste — uyum raporu ({date.today():%Y-%m-%d})", "",
           "Kaynak: `koruma/uyum-kontrol-listesi.md` (satırlar birebir kopyalandı), üretici `araclar/uyum_raporu.py`.",
           "Durum: " + ", ".join(f"{k} {v}" for k, v in sorted(sayac.items())) + f" — toplam {sum(sayac.values())}.",
           "\"gelkansoft\" yazan eksikler sunucu/site/Paddle işidir (ürün reposunda yapılamaz).", "", "---", ""]
    CIKTI.write_text("\n".join(ust + satirlar) + "\n", encoding="utf-8")
    return sayac


if __name__ == "__main__":
    print(main())
