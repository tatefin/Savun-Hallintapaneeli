from savupaneeli import muotoilu


def test_minuutteja():
    nyt = 1_800_000_000
    assert muotoilu.minuutteja(nyt + 20, nyt) == "nyt"
    assert muotoilu.minuutteja(nyt + 90, nyt) == "1 min"
    assert muotoilu.minuutteja(nyt + 9 * 60 + 59, nyt) == "9 min"
    assert muotoilu.minuutteja(nyt + 600, nyt) == muotoilu.helsinki(nyt + 600).strftime("%H:%M")


def test_luku_ja_euro():
    assert muotoilu.luku(94210.5, 0) == "94\u202f210"
    assert muotoilu.luku(-4.2, 1) == "\u22124,2"
    assert muotoilu.luku(1234567.891, 2) == "1\u202f234\u202f567,89"
    assert muotoilu.euro(4.8) == "4,80\u00a0€"


def test_helsinki_kesaaika():
    assert muotoilu.helsinki(1792886400).strftime("%H:%M") == "03:00"
    assert muotoilu.helsinki(1792890000).strftime("%H:%M") == "03:00"


def test_desimaalierotin_kielen_mukaan():
    from savupaneeli import kieli
    try:
        kieli.aseta_kieli("en")
        assert muotoilu.luku(1234.5, 1) == "1\u202f234.5"
        kieli.aseta_kieli("sv")
        assert muotoilu.luku(1234.5, 1) == "1\u202f234,5"
    finally:
        kieli.aseta_kieli("fi")
    assert muotoilu.luku(1234.5, 1) == "1\u202f234,5"
