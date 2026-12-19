import time

from PySide6.QtWidgets import QLabel

from savupaneeli.asetukset import Asetukset
from savupaneeli.asiakas import SavuAsiakas
from savupaneeli.nakymat.etusivu import VALIT
from savupaneeli.nakymat.yleiset import ListaNakyma
from savupaneeli.paaikkuna import PaaIkkuna
from savupaneeli.ruudut.arvonnat import ArvontaRuutu
from savupaneeli.ruudut.kissa import KissaRuutu
from savupaneeli.ruudut.pohja import Ruutu
from savupaneeli.ruudut.uutiset import UutisRuutu
from stubit import StubAsiakas


def tekstit(w):
    return " | ".join(l.text() for l in w.findChildren(QLabel))


def test_etusivun_paivitysvali_enintaan_5_min():
    assert all(vali <= 300 for _, vali in VALIT.values())
    assert {"arvonnat", "uutiset"} <= set(VALIT)


def test_etusivulla_yhdeksan_ruutua(qtbot):
    a = StubAsiakas({"lotto": {"paiva": "12.12.2026", "numerot": ["1"], "lisanumerot": [], "voitonjako": []},
                     "eurojackpot": {"paiva": "18.12.2026", "numerot": ["2"], "tahdet": ["3"], "voitonjako": []},
                     "uutiset": []})
    w = PaaIkkuna(Asetukset(), "k", luo_asiakas=lambda *x: a, tallenna=lambda *x: None)
    qtbot.addWidget(w)
    assert len(w.etusivu.findChildren(Ruutu)) == 9
    w.close()


def test_arvontaruutu_nayttaa_molemmat(qtbot):
    r = ArvontaRuutu(); qtbot.addWidget(r)
    r.aseta_data({"lotto": {"paiva": "12.12.2026", "numerot": ["13", "15", "17", "20", "24", "33", "34"], "lisanumerot": ["21"], "plus": "15"},
                  "eurojackpot": {"paiva": "18.12.2026", "numerot": ["2", "17", "26", "40", "46"], "tahdet": ["4", "6"], "potti": "n. 56 milj. €"}})
    t = tekstit(r)
    for n in ("13", "34", "21", "46", "4", "6", "12.12.2026", "18.12.2026", "n. 56 milj. €"):
        assert n in t, n


def test_arvontaruutu_toinen_puuttuu(qtbot):
    r = ArvontaRuutu(); qtbot.addWidget(r)
    r.aseta_data({"lotto": {"virhe": "Tietoa ei saatu"}, "eurojackpot": {"paiva": "18.12.2026", "numerot": ["2"], "tahdet": ["4"]}})
    t = tekstit(r)
    assert "Tietoa ei saatu" in t and "18.12.2026" in t


def test_uutisruutu_kolme_uusinta_linkkeina(qtbot):
    r = UutisRuutu(); qtbot.addWidget(r)
    r.aseta_data([{"otsikko": f"Uutinen {i} & <b>", "linkki": f"https://esim.fi/{i}"} for i in range(10)])
    linkit = [l for l in r.findChildren(QLabel) if "href" in l.text()]
    assert len(linkit) == 3
    assert linkit[0].openExternalLinks()
    assert "https://esim.fi/0" in linkit[0].text() and "&amp;" in linkit[0].text()


def test_kissa_herää_ja_silitys_kehraa(qtbot):
    k = KissaRuutu(kaynnistysaika_ms=50); qtbot.addWidget(k)
    assert k.naama.text() == "😴"
    qtbot.waitUntil(lambda: k.naama.text() == "🐱", timeout=2000)
    k.silita(); k.silita()
    assert k.naama.text() == "😻"
    assert k.purr.text() == "> purrr ×2"
    qtbot.waitUntil(lambda: k.naama.text() == "🐱", timeout=3000)


def test_avainvirhe_merkitaan_kaikkiin_ruutuihin(qtbot):
    w = PaaIkkuna(Asetukset(), "k", luo_asiakas=lambda *x: StubAsiakas(), tallenna=lambda *x: None)
    qtbot.addWidget(w)
    w.paivitin.virhe.emit("hsl", "API-avain puuttuu tai on väärä — tarkista asetukset", "avain")
    for avain, r in w.etusivu.ruudut.items():
        if avain != "kissa":
            assert r._virhe.isVisibleTo(r) and "API-avain" in r._virhe.text(), type(r).__name__
    w.close()


def test_asiakkaan_yhteysaikakatkaisu_lyhyt():
    a = SavuAsiakas("http://x", "k")
    assert a._http.timeout.connect == 5
    assert a._http.timeout.read == 25


def test_nakymat_paivittyvat_5_min_valein_kun_nakyvissa(qtbot):
    n = ListaNakyma(StubAsiakas({"x": []}), "x", [("A", "a")])
    qtbot.addWidget(n)
    n.show()
    n.avattu()
    assert n.automaatti.interval() == 300_000 and n.automaatti.isActive()
    n.hide()
    assert not n.automaatti.isActive()


def test_lampo_aikavalin_muutos_viivastetaan_ja_vanha_vastaus_hylataan(qtbot):
    from savupaneeli.nakymat.lampo import LampoNakyma
    a = StubAsiakas({"historia/sarjat": {"sarjat": ["koti"], "seuratut": []},
                     "historia": lambda **p: {"sarja": p["sarja"], "pisteet": [{"ts": p["loppu"], "arvo": 20.0}]}})
    n = LampoNakyma(a); qtbot.addWidget(n)
    n.avattu()
    qtbot.waitUntil(lambda: "koti" in n.kayrat, timeout=2000)
    n.vali.setCurrentIndex(n.vali.findData("oma"))
    qtbot.wait(700)
    ennen = len([k for k in a.kutsut if k[0] == "historia"])
    for i in range(5):
        n.alku.setDateTime(n.alku.dateTime().addSecs(-3600))
    qtbot.wait(100)
    assert len([k for k in a.kutsut if k[0] == "historia"]) == ennen
    qtbot.wait(700)
    assert len([k for k in a.kutsut if k[0] == "historia"]) == ennen + 1
    # vanhan pyynnön vastaus ei korvaa uudempaa
    n._piirra("koti", {"pisteet": [{"ts": 1, "arvo": 99.0}]}, pyynto=0)
    assert n._viimeisimmat["koti"]["arvo"] != 99.0


def test_kissan_naama_kayttaa_emojifonttia_isona(qtbot):
    k = KissaRuutu(kaynnistysaika_ms=10); qtbot.addWidget(k)
    k.show()
    # Qt ei piirrä Noto Color Emojin bittikarttaglyfejä isona; Twemoji (COLR) piirtyy.
    from PySide6.QtGui import QFontDatabase
    if "Twemoji" in QFontDatabase.families():
        assert k.naama.fontInfo().family() == "Twemoji"
    assert k.naama.fontInfo().pointSizeF() >= 30


def test_kotilampo_graafi_ei_veny(qtbot):
    from savupaneeli.ruudut.kotilampo import KotiLampoRuutu
    r = KotiLampoRuutu(); qtbot.addWidget(r)
    assert r.graafi.maximumHeight() <= 120


def test_sahko_tyhja_tuntilista_ei_kaada(qtbot):
    from savupaneeli.nakymat.sahko import SahkoNakyma
    n = SahkoNakyma(StubAsiakas()); qtbot.addWidget(n)
    n._tunnit({"kaikki": [], "keski": 0})
    assert n.pylvaat is None
    assert "Hintoja ei ole vielä julkaistu" in n.yhteenveto.text()
