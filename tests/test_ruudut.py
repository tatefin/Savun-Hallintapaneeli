import time

from PySide6.QtWidgets import QApplication, QLabel

from savupaneeli import teemat
from savupaneeli.ikonit import ikoni
from savupaneeli.ruudut.hsl import HslRuutu
from savupaneeli.ruudut.kotilampo import KotiLampoRuutu
from savupaneeli.ruudut.kurssit import KurssiRuutu
from savupaneeli.ruudut.nimipaivat import NimipaivaRuutu
from savupaneeli.ruudut.saa import SaaRuutu
from savupaneeli.ruudut.synttarit import SynttariRuutu


def tekstit(w):
    return " | ".join(l.text() for l in w.findChildren(QLabel))


def test_hsl_tyhja_nayttaa_ei_lahtoja(qtbot):
    r = HslRuutu(); qtbot.addWidget(r)
    r.aseta_data([])
    assert "Ei lähtöjä" in tekstit(r)


def test_hsl_kolme_lahtoa(qtbot):
    r = HslRuutu(); qtbot.addWidget(r)
    nyt = time.time()
    r.aseta_data([{"linja": "20", "suunta": "Munkkiniemi", "hetki": nyt + 150, "pysakki": "Kamppi"},
                  {"linja": "14", "suunta": "Hernesaari", "hetki": nyt + 400, "pysakki": "Kamppi"},
                  {"linja": "20", "suunta": "Munkkiniemi", "hetki": nyt + 2000, "pysakki": "Kamppi"}], nyt=nyt)
    assert len(r.rivit) == 3
    assert r.rivit[0][2].text() == "2 min"


def test_virhe_ja_vanhentunut(qtbot):
    r = SaaRuutu(); qtbot.addWidget(r)
    r.aseta_virhe("Säätietoja ei löytynyt: X")
    assert "Säätietoja ei löytynyt: X" in tekstit(r)
    r.aseta_vanhentunut(True)
    assert r.property("vanhentunut") is True


def test_saa_nayttaa_lammon(qtbot):
    r = SaaRuutu(); qtbot.addWidget(r)
    r.aseta_data({"paikka": "Tampere", "lampo": -4.2, "kuvaus": "Pilvistä", "koodi": 1006, "paiva": True, "tuuliMs": 3.0, "tuntuu": -8, "kosteus": 90, "min": -6, "max": -2, "tunnit": []})
    t = tekstit(r)
    assert "\u22124,2 °C" in t and "Pilvistä" in t and "Tampere" in t


def test_kurssi_lasku_kayttaa_trending_down(qtbot):
    r = KurssiRuutu(); qtbot.addWidget(r)
    r.aseta_data([{"ticker": "ETH-USD", "nimi": "Ethereum", "hinta": 3380, "muutos": -12, "muutosProsentti": -0.4, "valuutta": "USD"},
                  {"ticker": "BTC-USD", "nimi": "Bitcoin", "hinta": 94210, "muutos": 50, "muutosProsentti": 0.1, "valuutta": "USD"},
                  {"ticker": "XXX", "virhe": "Kurssia ei saatu"}])
    assert r.rivit[0]["ikoni"] == "trending-down"
    assert r.rivit[1]["ikoni"] == "trending-up"
    assert "Kurssia ei saatu" in tekstit(r)


def test_kotilampo(qtbot):
    r = KotiLampoRuutu(); qtbot.addWidget(r)
    r.aseta_data({"nyt": {"ts": 1700003600, "arvo": 21.64}, "pisteet": [{"ts": 1700000000, "arvo": 21.1}, {"ts": 1700003600, "arvo": 21.64}]})
    assert "21,6 °C" in tekstit(r)
    assert len(r.kayra.getData()[0]) == 2


def test_nimipaivat_ja_synttarit(qtbot):
    n = NimipaivaRuutu(); qtbot.addWidget(n)
    n.aseta_data(["Aapo", "Aappo"])
    assert "Aapo, Aappo" in tekstit(n)
    s = SynttariRuutu(); qtbot.addWidget(s)
    s.aseta_data([])
    assert "Ei synttäreitä lähiaikoina" in tekstit(s)
    s.aseta_data([{"paiva": "12-20", "nimet": ["Pekka"], "paivia": 0}, {"paiva": "12-29", "nimet": ["Liisa"], "paivia": 9}])
    t = tekstit(s)
    assert "Tänään" in t and "Pekka" in t and "29.12." in t


def test_kaikki_teemat_kaytettavissa(qtbot):
    app = QApplication.instance()
    assert set(teemat.TEEMAT) == {"pinkki", "violetti", "moderni"}
    for nimi in teemat.TEEMAT:
        teemat.kayta_teema(app, nimi)
        assert teemat.nykyinen().nimi == nimi
        assert app.styleSheet()


def test_ikoni_varitetaan(qtbot):
    i = ikoni("bus", "#ff0000", 24)
    img = i.pixmap(24, 24).toImage()
    varit = {img.pixelColor(x, y).name() for x in range(24) for y in range(24) if img.pixelColor(x, y).alpha() > 200}
    assert varit == {"#ff0000"}


def test_synttarinimet_eivat_ole_htmlaa(qtbot):
    s = SynttariRuutu(); qtbot.addWidget(s)
    s.aseta_data([{"paiva": "12-29", "nimet": ["<@123>", "A & B"], "paivia": 9}])
    t = tekstit(s)
    assert "&lt;@123&gt;" in t and "A &amp; B" in t


def test_kotilampo_graafin_tausta_lapinakyva(qtbot):
    r = KotiLampoRuutu(); qtbot.addWidget(r)
    from PySide6.QtCore import Qt
    assert r.graafi.backgroundBrush().style() == Qt.NoBrush
    assert "transparent" in r.graafi.styleSheet()


def test_qss_ei_kayta_8_merkkista_hex_vareja():
    import re
    for t in teemat.TEEMAT.values():
        assert not re.search(r"#[0-9a-fA-F]{8}\b", teemat.qss(t)), t.nimi
