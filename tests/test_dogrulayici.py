from pasteguard.cekirdek import dogrulayici as d


def test_luhn():
    assert d.luhn("79927398713")
    assert not d.luhn("79927398710")


def test_kredi_karti():
    assert d.kredi_karti("4111 1111 1111 1111")
    assert d.kredi_karti("378282246310005")
    assert not d.kredi_karti("4111111111111112")
    assert not d.kredi_karti("0000000000000000")
    assert not d.kredi_karti("9783161484100")


def test_tckn():
    assert d.tckn("10000000146")
    assert not d.tckn("10000000147")
    assert not d.tckn("01234567890")
    assert not d.tckn("1000000014")


def test_iban():
    assert d.iban("TR330006100519786457841326")
    assert d.iban("tr33 0006 1005 1978 6457 8413 26")
    assert not d.iban("TR330006100519786457841327")
    assert not d.iban("XX330006100519786457841326")
    assert not d.iban("TR33000610051978645784132Ş")
