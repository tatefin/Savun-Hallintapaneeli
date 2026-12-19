from PySide6.QtWidgets import QLabel

from savupaneeli.asetukset import Asetukset
from savupaneeli.nakymat import rekisteroi_nakymat
from savupaneeli.nakymat.arvonnat import ArvontaNakyma
from savupaneeli.nakymat.sahko import SahkoNakyma
from savupaneeli.nakymat.savu import SavuNakyma
from savupaneeli.nakymat.uni import UniNakyma
from savupaneeli.nakymat.yleiset import Kentta, ListaNakyma
from stubit import StubAsiakas


def tekstit(w):
    return " | ".join(l.text() for l in w.findChildren(QLabel))


def test_listanakyma_tayttaa_rivit_ja_otsikot(qtbot):
    a = StubAsiakas({"liikenne/juna": [{"juna": "S36", "myohassa": 27, "asema": "RJP"}, {"juna": "IC20", "myohassa": 16, "asema": "STÖ"}]})
    n = ListaNakyma(a, "liikenne/juna", [("Juna", "juna"), ("Myöhässä (min)", "myohassa"), ("Asema", "asema")])
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: n.taulu.rowCount() == 2, timeout=2000)
    assert n.taulu.horizontalHeaderItem(1).text() == "Myöhässä (min)"
    assert n.taulu.item(0, 0).text() == "S36"
    assert n.taulu.item(0, 1).text() == "27"


def test_listanakyma_pakollinen_kentta_tyhja_ei_hae(qtbot):
    a = StubAsiakas({"th/haku": {"rivit": []}})
    n = ListaNakyma(a, "th/haku", [("Kunta", "kunta")], [Kentta("kunta", "Paikkakunta", pakollinen=True)], muunna=lambda d: d["rivit"])
    qtbot.addWidget(n)
    n.avattu()
    qtbot.wait(200)
    assert a.kutsut == []
    assert "Täytä" in n.viesti.text()


def test_listanakyma_virhe_nakyy(qtbot):
    n = ListaNakyma(StubAsiakas(), "eiole", [("A", "a")])
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: "Tuntematon reitti" in n.viesti.text(), timeout=2000)


def test_sahko_24_pylvasta_halvin_korostettu(qtbot):
    kaikki = [{"time": f"{h:02d}", "price": 5 + h % 7} for h in range(24)]
    kaikki[4]["price"] = 1.0
    a = StubAsiakas({"sahko": {"halvin": {"time": "04", "price": 1.0}, "kallein": {"time": "06", "price": 11}, "keski": "7.5", "kaikki": kaikki}})
    n = SahkoNakyma(a)
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: n.pylvaat is not None, timeout=2000)
    harjat = n.pylvaat.opts["brushes"]
    assert len(harjat) == 24
    assert harjat[4] != harjat[0]
    assert "1,00 c/kWh" in tekstit(n)


def test_uni_laskee_savun_kaavalla(qtbot):
    a = StubAsiakas({"uni": lambda **p: {"kokonais": 89, "osat": {"kesto": 91, "syva": 85, "kevyt": 85, "rem": 100, "heraamiset": 80}}})
    n = UniNakyma(a)
    qtbot.addWidget(n)
    n.tunnit.setValue(7); n.syva.setValue(20); n.kevyt.setValue(50); n.rem.setValue(20); n.heraamiset.setValue(2)
    n.laske()
    qtbot.waitUntil(lambda: "89" in n.tulos.text(), timeout=2000)
    assert a.kutsut[-1] == ("uni", {"tunnit": 7.0, "syva": 20.0, "kevyt": 50.0, "rem": 20.0, "heraamiset": 2})


def test_savu_pp2_puuttuu(qtbot):
    a = StubAsiakas({"savu": {"cpu": 50.1, "uptimeS": 90061, "kuorma": [0.4, 0.2, 0.1], "pp2": None, "tm": None}})
    n = SavuNakyma(a)
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: "PP2-host ei listalla" in tekstit(n), timeout=2000)
    t = tekstit(n)
    assert "50,1 °C" in t and "1 pv 1 h" in t


def test_arvonnat_numerot(qtbot):
    a = StubAsiakas({"lotto": {"paiva": "12.12.2026", "numerot": ["13", "15", "17", "20", "24", "33", "34"], "lisanumerot": ["21"], "plus": "15", "voitonjako": []},
                     "eurojackpot": {"paiva": "18.12.2026", "numerot": ["2", "17", "26", "40", "46"], "tahdet": ["4", "6"], "voitonjako": [], "potti": "n. 56 milj. €", "seuraava": "tiistaina 22.12. klo 20.04"}})
    n = ArvontaNakyma(a)
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: "46" in tekstit(n) and "34" in tekstit(n), timeout=2000)
    assert "n. 56 milj. €" in tekstit(n)


def test_kaikki_nakymat_rekisteroityvat(qtbot):
    from savupaneeli.paaikkuna import PaaIkkuna
    w = PaaIkkuna(Asetukset(), "k", luo_asiakas=lambda *a: StubAsiakas(), tallenna=lambda *a: None)
    qtbot.addWidget(w)
    rekisteroi_nakymat(w)
    nimet = [w.valikko.item(i).text() for i in range(w.valikko.count())]
    for odotettu in ["Etusivu", "Lämpöseuranta", "Sää", "Sähkö", "Kurssit", "Liikenne", "Alko", "Lotto ja Eurojackpot",
                     "Tilannehuone", "Uutiset", "TV-elokuvat", "Trackmania", "Nimet", "Kalenteri", "Uni", "Savu"]:
        assert odotettu in nimet, odotettu
    w.close()


def test_kurssihaku_nimella_hakee_tickerin_ja_kurssin(qtbot):
    from savupaneeli.nakymat.kurssit import KurssiNakyma
    a = StubAsiakas({"kurssi/haku": {"ticker": "NOKIA.HE"},
                     "kurssi": lambda **p: {"nimi": "Nokia Oyj", "ticker": p["ticker"], "valuutta": "EUR", "hinta": 7.7, "muutos": 0.5,
                                            "muutosProsentti": 6.9, "pisteet": [{"pvm": 1, "hinta": 7.2}, {"pvm": 2, "hinta": 7.7}]}})
    n = KurssiNakyma(a, lambda: Asetukset())
    qtbot.addWidget(n)
    n.hakukentta.setText("Nokia")
    n.paivita()
    qtbot.waitUntil(lambda: "Nokia Oyj" in n.otsikko.text(), timeout=2000)
    assert ("kurssi", {"ticker": "NOKIA.HE", "aikavali": "1mo"}) in a.kutsut


def test_kalenteri_piilottaa_menneet_laskurit(qtbot):
    import time as _t
    from savupaneeli.nakymat.kalenteri import KalenteriNakyma
    nyt = _t.time()
    a = StubAsiakas({"liputus": {"liputus": None}, "nimipaivat": {"nimet": []},
                     "laskurit": [{"avain": "muk:1", "nimi": "Mennyt", "kohde": nyt - 86400}, {"avain": "joulu", "nimi": "Joulu", "kohde": nyt + 86400 * 5}]})
    n = KalenteriNakyma(a, lambda: Asetukset(guild="1"))
    qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: "Joulu" in tekstit(n), timeout=2000)
    assert "Mennyt" not in tekstit(n)


def test_savu_webkameranappi_vain_kun_osoite_asetettu(qtbot):
    from PySide6.QtWidgets import QPushButton
    napit = lambda n: [b.text() for b in n.findChildren(QPushButton)]
    ilman = SavuNakyma(StubAsiakas(), lambda: Asetukset())
    qtbot.addWidget(ilman)
    assert "Webkamera" not in napit(ilman) and "Web-hallintapaneeli" in napit(ilman)
    kanssa = SavuNakyma(StubAsiakas(), lambda: Asetukset(webkamera="http://kamera.lan/"))
    qtbot.addWidget(kanssa)
    assert "Webkamera" in napit(kanssa)


def test_asetusdialogi_palauttaa_kielen_ja_webkameran(qtbot):
    from savupaneeli.nakymat.asetukset_dialogi import AsetusDialogi
    d = AsetusDialogi(Asetukset(kieli="sv"), "k")
    qtbot.addWidget(d)
    assert d.kieli.currentData() == "sv"
    d.kieli.setCurrentIndex(d.kieli.findData("en"))
    d.webkamera.setText("  http://kamera.lan/ ")
    a, _ = d.tulos()
    assert a.kieli == "en" and a.webkamera == "http://kamera.lan/"
