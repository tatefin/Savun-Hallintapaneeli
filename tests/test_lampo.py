from savupaneeli.nakymat.lampo import LampoNakyma, aikavali, oletusnimi, sarjan_nimi, tallenna_csv
from savupaneeli.paivitin import Taustahaku
from stubit import StubAsiakas

NYT = 1_797_670_000


def test_aikavali():
    assert aikavali("24h", NYT) == (NYT - 86400, NYT)
    assert aikavali("7vrk", NYT) == (NYT - 7 * 86400, NYT)
    assert aikavali("30vrk", NYT) == (NYT - 30 * 86400, NYT)


def test_sarjan_nimi():
    assert sarjan_nimi("koti") == "Kämppä"
    assert sarjan_nimi("savu_cpu") == "Savu CPU"
    assert sarjan_nimi("ulko_tampere") == "Ulko: Tampere"
    assert sarjan_nimi("ulko_hämeenlinna") == "Ulko: Hämeenlinna"


def test_oletusnimi():
    assert oletusnimi("koti", NYT - 86400, NYT) == "koti_2026-12-18_2026-12-19.csv"


def test_tallenna_csv_kirjoittaa_palvelimen_tavut(tmp_path):
    a = StubAsiakas({("lataa", "historia"): b"\xef\xbb\xbfaika;arvo\n2026-12-19 10:00;21,5\n"})
    polku = tmp_path / "k.csv"
    tallenna_csv(a, "koti", 1, 2, str(polku))
    assert polku.read_bytes() == b"\xef\xbb\xbfaika;arvo\n2026-12-19 10:00;21,5\n"


def test_taustahaku(qtbot):
    h = Taustahaku(StubAsiakas({"x": {"a": 1}}))
    tulos = []
    h.hae("x", {}, tulos.append, lambda v: tulos.append(("virhe", v)))
    qtbot.waitUntil(lambda: tulos == [{"a": 1}], timeout=2000)
    h.hae("eiole", {}, tulos.append, lambda v: tulos.append(("virhe", v)))
    qtbot.waitUntil(lambda: len(tulos) == 2, timeout=2000)
    assert tulos[1] == ("virhe", "Tuntematon reitti")


def test_tyhja_sarja_nayttaa_viestin(qtbot):
    a = StubAsiakas({"historia/sarjat": {"sarjat": ["koti", "savu_cpu"], "seuratut": []},
                     "historia": lambda **p: {"sarja": p["sarja"], "pisteet": []}})
    n = LampoNakyma(a)
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: "Ei mittauksia valitulla aikavälillä" in n.viesti.text(), timeout=3000)


def test_sarjat_piirretaan(qtbot):
    a = StubAsiakas({"historia/sarjat": {"sarjat": ["koti", "savu_cpu"], "seuratut": []},
                     "historia": lambda **p: {"sarja": p["sarja"], "pisteet": [{"ts": NYT - 60, "arvo": 21.0}, {"ts": NYT, "arvo": 21.5}]}})
    n = LampoNakyma(a)
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: len(n.kayrat) == 1 and len(n.kayrat["koti"].getData()[0]) == 2, timeout=3000)
    assert "21,5 °C" in n.nykyarvot.text()
