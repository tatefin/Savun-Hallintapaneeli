from PySide6.QtWidgets import QLineEdit, QMenu

from savupaneeli.asettelu import Paikka, oletus
from savupaneeli.asetukset import Asetukset
from savupaneeli.luettelo import VALMIIT, ominaisuudet
from savupaneeli.nakymat.etusivu import Etusivu, NakymaRuutu
from savupaneeli.nakymat.sahko import SahkoNakyma
from savupaneeli.nakymat.yleiset import ListaNakyma
from savupaneeli.paaikkuna import PaaIkkuna
from savupaneeli.paivitin import Paivitin
from stubit import StubAsiakas


class Tallennin:
    def __init__(self):
        self.viimeisin = None

    def __call__(self, paikat):
        self.viimeisin = [Paikka(p.id, p.tyyppi, p.leveys, p.korkeus, dict(p.asetukset)) for p in paikat]


def etusivu(qtbot, paikat=None, asiakas=None, asetukset=None):
    a = asiakas or StubAsiakas({"sahko": {"tunnit": []}, "hsl/hairiot": []})
    p = Paivitin(a)
    t = Tallennin()
    e = Etusivu(p, lambda: asetukset or Asetukset(), paikat if paikat is not None else oletus(), t)
    qtbot.addWidget(e)
    e.show()
    return e, p, a, t


def sijainti(e, id):
    g = e.ruudukko
    i = g.indexOf(e.kehykset[id])
    return g.getItemPosition(i)  # (rivi, sarake, rivejä, sarakkeita)


def test_oletusasettelu_ruudukossa(qtbot):
    e, *_ = etusivu(qtbot)
    assert list(e.ruudut) == [p.id for p in oletus()]
    assert sijainti(e, "hsl") == (0, 0, 1, 2)
    assert sijainti(e, "synttarit") == (3, 2, 1, 1)


def test_lisaa_upotettu_nakyma_ja_tallenna(qtbot):
    e, p, a, t = etusivu(qtbot)
    id = e.lisaa("nakyma:sahko")
    assert id == "nakyma:sahko"
    r = e.ruudut[id]
    assert isinstance(r, NakymaRuutu) and isinstance(r.nakyma, SahkoNakyma)
    assert r._otsikko.text() == "Sähkö"
    assert t.viimeisin[-1].tyyppi == "nakyma:sahko"
    qtbot.waitUntil(lambda: any(k[0] == "sahko" for k in a.kutsut), timeout=2000)


def test_valilehden_upotus_saa_ryhman_nimen(qtbot):
    e, *_ = etusivu(qtbot, paikat=[])
    id = e.lisaa("nakyma:liikenne/hairiot")
    assert e.ruudut[id]._otsikko.text() == "Liikenne · HSL-häiriöt"


def test_toinen_hsl_ruutu_omilla_asetuksilla(qtbot):
    e, p, a, t = etusivu(qtbot, paikat=[Paikka("hsl", "hsl", 2)])
    p.kaynnista()
    id = e.lisaa("hsl")
    assert id == "hsl-2"
    e.aseta_ruudun_asetukset(id, {"pysakki": "Pasila", "linja": "550"})
    assert p._rek["hsl-2"].params_fn() == {"pysakki": "Pasila", "linja": "550"}
    assert p._rek["hsl"].params_fn() == {"pysakki": "Kamppi", "linja": ""}
    assert p._rek["hsl-2"].ajastin is not None and p._rek["hsl-2"].ajastin.isActive()
    qtbot.waitUntil(lambda: ("hsl/lahdot", {"pysakki": "Pasila", "linja": "550"}) in a.kutsut, timeout=2000)
    qtbot.waitUntil(lambda: "Pasila" in e.ruudut[id]._otsikko.text(), timeout=2000)
    assert t.viimeisin[1].asetukset == {"pysakki": "Pasila", "linja": "550"}


def test_poista_lopettaa_haut(qtbot):
    e, p, a, t = etusivu(qtbot)
    p.kaynnista()
    e.poista("saa")
    assert "saa" not in e.ruudut and "saa" not in p._rek
    assert "saa" not in [x.id for x in t.viimeisin]


def test_siirra_ja_leveys(qtbot):
    e, p, a, t = etusivu(qtbot)
    e.siirra("synttarit", "hsl")
    assert sijainti(e, "synttarit") == (0, 0, 1, 1)
    e.aseta_leveys("synttarit", 3)
    assert sijainti(e, "synttarit") == (0, 0, 1, 3)
    assert sijainti(e, "hsl") == (1, 0, 1, 2)
    assert [x.id for x in t.viimeisin][0] == "synttarit" and t.viimeisin[0].leveys == 3


def test_korkeus_upotetulle(qtbot):
    e, *_ = etusivu(qtbot, paikat=[])
    id = e.lisaa("nakyma:sahko")
    e.aseta_korkeus(id, "korkea")
    assert e.ruudut[id].height() == 560 or e.ruudut[id].minimumHeight() == 560


def test_muokkaustila_nayttaa_ja_piilottaa_tyokalut(qtbot):
    e, *_ = etusivu(qtbot)
    assert not e.kehykset["hsl"].tyokalut.isVisible()
    assert not e.muokkauspalkki.isVisible()
    e.aseta_muokkaustila(True)
    assert e.kehykset["hsl"].tyokalut.isVisible() and e.muokkauspalkki.isVisible()
    assert e.kehykset["hsl"].asetusnappi.isVisible()        # hsl:llä on omat asetukset
    assert not e.kehykset["kissa"].asetusnappi.isVisible()   # kissalla ei
    e.aseta_muokkaustila(False)
    assert not e.kehykset["hsl"].tyokalut.isVisible()


def test_lisaa_valikossa_kaikki_ominaisuudet(qtbot):
    e, *_ = etusivu(qtbot)
    valikko = e.lisaa_valikko()
    tyypit = set()

    def keraa(m: QMenu):
        for a in m.actions():
            if a.menu():
                keraa(a.menu())
            elif a.data():
                tyypit.add(a.data())
    keraa(valikko)
    assert tyypit == set(VALMIIT) | {f"nakyma:{o.tunnus}" for o in ominaisuudet()}


def test_palauta_oletus(qtbot):
    e, p, a, t = etusivu(qtbot, paikat=[Paikka("x", "nakyma:sahko")])
    e.palauta_oletus()
    assert list(e.ruudut) == [x.id for x in oletus()]
    assert "x" not in e.ruudut


def test_upotetun_hakukentat_muistetaan(qtbot):
    e, p, a, t = etusivu(qtbot, paikat=[], asiakas=StubAsiakas({"nimipaiva": {"nimi": "Aapo", "paivat": ["01-02"], "seuraava": "01-02", "paivia": 3}}))
    id = e.lisaa("nakyma:nimet/nimipaiva")
    kentta = e.ruudut[id].nakyma.kentat["nimi"]
    kentta.setText("Aapo")
    kentta.editingFinished.emit()
    assert t.viimeisin[0].asetukset == {"kentat": {"nimi": "Aapo"}}
    e2, *_ = etusivu(qtbot, paikat=t.viimeisin)
    assert e2.ruudut[id].nakyma.kentat["nimi"].text() == "Aapo"


def test_tuntematon_asetus_ei_kaada(qtbot):
    e, *_ = etusivu(qtbot, paikat=[Paikka("saa", "saa", 1, "normaali", {"paikkakunta": "Oulu"})])
    assert e.paivitin._rek["saa"].params_fn() == {"paikkakunta": "Oulu", "seuraa": "1"}


def test_paaikkuna_tallentaa_asettelun_ja_nappi_vain_etusivulla(qtbot):
    tallennetut = []
    a = StubAsiakas()
    w = PaaIkkuna(Asetukset(), "k", luo_asiakas=lambda *x: a, tallenna=lambda *x: None,
                  asettelu=[Paikka("saa", "saa")], tallenna_asettelu=tallennetut.append)
    qtbot.addWidget(w)
    w.show()
    assert list(w.etusivu.ruudut) == ["saa"]
    assert w.muokkaa_nappi.isVisible()
    w.muokkaa_nappi.click()
    assert w.etusivu.muokkaustila
    w.etusivu.lisaa("kissa")
    assert [x.id for x in tallennetut[-1]] == ["saa", "kissa"]
    from savupaneeli.nakymat import rekisteroi_nakymat
    rekisteroi_nakymat(w)
    w.nayta("sahko")
    assert not w.muokkaa_nappi.isVisible()
    w.close()


def test_pudotus_ennen_tai_jalkeen_kohteen(qtbot):
    e, *_ = etusivu(qtbot, paikat=[Paikka(i, "kissa") for i in "abcd"])
    e.siirra_suhteessa("a", "c", jalkeen=True)
    assert [p.id for p in e.paikat] == ["b", "c", "a", "d"]
    e.siirra_suhteessa("d", "b", jalkeen=False)
    assert [p.id for p in e.paikat] == ["d", "b", "c", "a"]
    e.siirra_suhteessa("b", "a", jalkeen=True)
    assert [p.id for p in e.paikat] == ["d", "c", "a", "b"]
    e.siirra_suhteessa("x", "a", jalkeen=True)   # tuntematon ei muuta mitään
    assert [p.id for p in e.paikat] == ["d", "c", "a", "b"]
