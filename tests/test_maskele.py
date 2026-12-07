from pasteguard.cekirdek.maskele import geri_coz, maskele
from pasteguard.cekirdek.tespit import tespit
from tests.ornekler import POZITIF


def _maskele(metin, eslesme=None):
    return maskele(metin, tespit(metin), eslesme)


def test_gidis_donus_ve_sizinti_yok():
    metin = "\n".join(m for m, _, _ in POZITIF)
    maskeli, eslesme = _maskele(metin)
    assert geri_coz(maskeli, eslesme) == metin
    for _, _, deger in POZITIF:
        assert deger not in maskeli
    assert tespit(maskeli) == []


def test_ayni_deger_ayni_yer_tutucu():
    maskeli, eslesme = _maskele("a@firma.com, b@firma.com, a@firma.com")
    assert maskeli == "[EMAIL_1], [EMAIL_2], [EMAIL_1]"
    assert len(eslesme) == 2


def test_onceki_eslesme_korunur():
    _, eslesme = _maskele("a@firma.com")
    maskeli, eslesme = _maskele("b@firma.com ve a@firma.com", eslesme)
    assert maskeli == "[EMAIL_2] ve [EMAIL_1]"


def test_metindeki_yer_tutucuyla_cakismaz():
    metin = "[EMAIL_1] şablonu: a@firma.com"
    maskeli, eslesme = _maskele(metin)
    assert maskeli == "[EMAIL_1] şablonu: [EMAIL_2]"
    assert geri_coz(maskeli, eslesme) == metin


def test_yanit_geri_cozulur():
    _, eslesme = _maskele("TCKN 10000000146 ve a@firma.com")
    yanit = "Kayıt [TCKN_1] için [EMAIL_1] adresine yazın. [EMAIL_9] bilinmiyor."
    assert geri_coz(yanit, eslesme) == "Kayıt 10000000146 için a@firma.com adresine yazın. [EMAIL_9] bilinmiyor."


def test_onek_ile_dosyadaki_yer_tutucu_cakismaz():
    metin = "Şablon [EMAIL_1], gerçek: a@firma.com"
    maskeli, eslesme = maskele(metin, tespit(metin), onek="PG1A2B3C_")
    assert maskeli == "Şablon [EMAIL_1], gerçek: [PG1A2B3C_EMAIL_1]"
    assert geri_coz(maskeli, eslesme) == metin


def test_ayrilmis_ad_verilmez():
    metin = "a@firma.com"
    maskeli, _ = maskele(metin, tespit(metin), onek="PGX_", ayrilmis={"[PGX_EMAIL_1]"})
    assert maskeli == "[PGX_EMAIL_2]"
