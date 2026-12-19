import httpx
import pytest

from savupaneeli.asiakas import ApiVirhe, AvainVirhe, SavuAsiakas, YhteysVirhe


def asiakas(kasittelija):
    return SavuAsiakas("https://savu.test/savu-api", "avain", transport=httpx.MockTransport(kasittelija))


def test_onnistunut_haku_palauttaa_datan_ja_lahettaa_avaimen():
    nahty = {}

    def k(req):
        nahty["auth"] = req.headers["authorization"]
        nahty["url"] = str(req.url)
        return httpx.Response(200, json={"ok": True, "data": {"a": 1}, "haettu": 1})

    assert asiakas(k).hae("saa", paikkakunta="Tampere") == {"a": 1}
    assert nahty["auth"] == "Bearer avain"
    assert nahty["url"] == "https://savu.test/savu-api/api/v1/saa?paikkakunta=Tampere"


def test_401_on_avainvirhe():
    with pytest.raises(AvainVirhe):
        asiakas(lambda r: httpx.Response(401, json={"ok": False, "virhe": "API-avain puuttuu tai on väärä"})).hae("koti")


def test_verkkovirhe_on_yhteysvirhe():
    def k(req):
        raise httpx.ConnectError("ei yhteyttä")

    with pytest.raises(YhteysVirhe):
        asiakas(k).hae("koti")


def test_502_on_apivirhe_palvelimen_viestilla():
    with pytest.raises(ApiVirhe) as e:
        asiakas(lambda r: httpx.Response(502, json={"ok": False, "virhe": "Säätietoja ei löytynyt: X"})).hae("saa", paikkakunta="X")
    assert e.value.viesti == "Säätietoja ei löytynyt: X"
    assert e.value.status == 502


def test_ei_json_vastaus_on_apivirhe():
    with pytest.raises(ApiVirhe):
        asiakas(lambda r: httpx.Response(500, text="<html>Internal error</html>")).hae("koti")


def test_lataa_palauttaa_tavut():
    assert asiakas(lambda r: httpx.Response(200, content=b"\xef\xbb\xbfaika;arvo\n")).lataa("historia", sarja="koti", muoto="csv") == b"\xef\xbb\xbfaika;arvo\n"


def test_nginx_502_html_on_yhteysvirhe():
    for status in (502, 503, 504):
        with pytest.raises(YhteysVirhe):
            asiakas(lambda r, s=status: httpx.Response(s, text="<html>Bad Gateway</html>")).hae("koti")
