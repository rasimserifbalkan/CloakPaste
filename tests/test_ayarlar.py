from pasteguard.cekirdek.ayarlar import Ayarlar, kaydet, temiz_sozluk, yukle


def test_dosya_yoksa_varsayilan(tmp_path):
    assert yukle(tmp_path / "ayarlar.json") == (Ayarlar(), False)


def test_gidis_donus(tmp_path):
    yol = tmp_path / "alt" / "ayarlar.json"
    a = Ayarlar(her_yerde=True, kapali_turler=["eposta"], sozluk=["Acme", "Proje Kartal"])
    kaydet(a, yol)
    assert yukle(yol) == (a, False)
    assert not yol.with_name("ayarlar.json.tmp").exists()


def test_bozuk_dosya_kenara_alinir(tmp_path):
    yol = tmp_path / "ayarlar.json"
    yol.write_text("{bozuk", encoding="utf-8")
    assert yukle(yol) == (Ayarlar(), True)
    assert not yol.exists()
    assert (tmp_path / "ayarlar.json.bozuk").read_text(encoding="utf-8") == "{bozuk"


def test_bilinmeyen_ve_yanlis_tur(tmp_path):
    yol = tmp_path / "ayarlar.json"
    yol.write_text('{"gelecek": 1, "her_yerde": "evet", "sozluk": ["Acme", 5, " acme ", ""]}', encoding="utf-8")
    a, bozuk = yukle(yol)
    assert not bozuk
    assert a.her_yerde is False
    assert a.sozluk == ["Acme"]


def test_temiz_sozluk():
    assert temiz_sozluk(["  Acme  Ltd ", "acme ltd", "", "Kartal"]) == ["Acme Ltd", "Kartal"]
