"""Henkilökohtaiset avaimet: mina-reitin rooli piilottaa omistajan näkymät ja palvelimella pois olevat ominaisuudet."""
from PySide6.QtCore import Qt

from savupaneeli.asetukset import Asetukset
from savupaneeli.nakymat import rekisteroi_nakymat
from savupaneeli.oikeudet import Oikeudet, oikeudet_vastauksesta
from savupaneeli.paaikkuna import PaaIkkuna
from stubit import StubAsiakas

KAYTTAJA = {"rooli": "kayttaja", "kayttaja": {"id": "11", "nimi": "alice"},
            "guildit": [{"id": "1", "nimi": "A", "ominaisuudet": {"saa": True, "osake": False, "tm": False}},
                        {"id": "2", "nimi": "B", "ominaisuudet": {}}]}


def ikkuna(qtbot, mina=None, asetukset=None, tallennetut=None):
    a = StubAsiakas({"mina": mina} if mina is not None else None)
    tallennetut = tallennetut if tallennetut is not None else []
    w = PaaIkkuna(asetukset or Asetukset(), "savu_x", luo_asiakas=lambda p, k: a,
                  tallenna=lambda s, k: tallennetut.append(s))
    rekisteroi_nakymat(w)
    qtbot.addWidget(w)
    w.show()
    return w, a


def nakyvat_valikossa(w):
    return [w.valikko.item(i).data(Qt.UserRole) for i in range(w.valikko.count()) if not w.valikko.item(i).isHidden()]


def lisaa_valikon_tyypit(menu):
    tyypit = []
    for act in menu.actions():
        if act.menu():
            tyypit += [a.data() for a in act.menu().actions() if a.isVisible()]
        elif act.data() and act.isVisible():
            tyypit.append(act.data())
    return tyypit


def test_oikeudet_vastauksesta_ja_sallittu():
    o = oikeudet_vastauksesta(KAYTTAJA)
    assert o.rooli == "kayttaja"
    assert not o.sallittu("kotilampo", "1")
    assert not o.sallittu("nakyma:lampo", "1")
    assert not o.sallittu("nakyma:savu", "1")
    assert o.sallittu("kissa", "1")
    assert not o.sallittu("kurssit", "1")           # osake pois palvelimella 1
    assert not o.sallittu("nakyma:kurssit", "1")
    assert not o.sallittu("nakyma:trackmania/uutiset", "1")
    assert o.sallittu("kurssit", "2")
    assert o.sallittu("saa", "1")
    assert o.sallittu("nakyma:liikenne/junat", "1")   # puuttuva feature = sallittu
    omistaja = Oikeudet()
    assert omistaja.sallittu("kotilampo", "") and omistaja.sallittu("nakyma:savu", "")


def test_kayttaja_ei_nae_omistajan_nakymia(qtbot):
    w, a = ikkuna(qtbot, KAYTTAJA)
    qtbot.waitUntil(lambda: w.oikeudet.rooli == "kayttaja", timeout=3000)
    nakyvat = nakyvat_valikossa(w)
    assert "lampo" not in nakyvat and "savu" not in nakyvat
    assert "kurssit" not in nakyvat and "trackmania" not in nakyvat  # palvelimen 1 featuret pois
    assert "saa" in nakyvat and "liikenne" in nakyvat
    tyypit = {w.etusivu.paikka(id).tyyppi for id in w.etusivu.ruudut}
    assert "kotilampo" not in tyypit and "kurssit" not in tyypit
    assert "hsl" in tyypit and "kissa" in tyypit
    valikko = lisaa_valikon_tyypit(w.etusivu.lisaa_valikko())
    assert "kotilampo" not in valikko and "nakyma:lampo" not in valikko and "nakyma:savu" not in valikko
    assert "nakyma:trackmania/uutiset" not in valikko and "nakyma:liikenne/junat" in valikko
    w.close()


def test_kayttajan_etusivu_ei_hae_kotilampoa(qtbot):
    w, a = ikkuna(qtbot, KAYTTAJA)
    qtbot.waitUntil(lambda: w.oikeudet.rooli == "kayttaja", timeout=3000)
    a.kutsut.clear()
    w.paivitin.paivita_nyt()
    qtbot.waitUntil(lambda: any(p == "saa" for p, _ in a.kutsut), timeout=3000)
    assert not any(p == "kotilampo" for p, _ in a.kutsut)
    w.close()


def test_piilotettu_ruutu_sailyy_asettelussa(qtbot):
    w, _ = ikkuna(qtbot, KAYTTAJA)
    qtbot.waitUntil(lambda: w.oikeudet.rooli == "kayttaja", timeout=3000)
    assert any(p.tyyppi == "kotilampo" for p in w.etusivu.paikat)
    w.aseta_oikeudet(Oikeudet())
    assert any(w.etusivu.paikka(id).tyyppi == "kotilampo" for id in w.etusivu.ruudut)
    w.close()


def test_vanha_palvelin_ilman_mina_reittia_nayttaa_kaiken(qtbot):
    w, a = ikkuna(qtbot)  # stub vastaa 404 Tuntematon reitti
    qtbot.waitUntil(lambda: any(p == "mina" for p, _ in a.kutsut), timeout=3000)
    qtbot.wait(50)
    assert w.oikeudet.rooli == "omistaja"
    assert "lampo" in nakyvat_valikossa(w) and "savu" in nakyvat_valikossa(w)
    w.close()


def test_tyhja_palvelinvalinta_saa_ensimmaisen_oman_palvelimen(qtbot):
    tallennetut = []
    w, _ = ikkuna(qtbot, KAYTTAJA, tallennetut=tallennetut)
    qtbot.waitUntil(lambda: w.asetukset.guild == "1", timeout=3000)
    assert tallennetut and tallennetut[-1].guild == "1"
    w.close()


def test_vieras_palvelinvalinta_vaihdetaan_omaan(qtbot):
    w, _ = ikkuna(qtbot, KAYTTAJA, asetukset=Asetukset(guild="999"))
    qtbot.waitUntil(lambda: w.asetukset.guild == "1", timeout=3000)
    w.close()


def test_avoin_piilotettu_nakyma_vaihtuu_etusivuun(qtbot):
    w, _ = ikkuna(qtbot)
    w.nayta("savu")
    w.aseta_oikeudet(oikeudet_vastauksesta(KAYTTAJA))
    assert w.valikko.currentItem().data(Qt.UserRole) == "etusivu"
    w.close()
