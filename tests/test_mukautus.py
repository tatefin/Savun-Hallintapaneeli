import json

from savupaneeli.asettelu import OLETUS, Paikka, lue_json, pakkaa, siirra, tallenna_json, uusi_id
from savupaneeli.luettelo import VALMIIT, ominaisuudet, valikko


def ids(paikat):
    return [p.id for p in paikat]


def test_oletus_vastaa_nykyista_asettelua():
    assert [(p.tyyppi, p.leveys) for p in OLETUS] == [
        ("hsl", 2), ("saa", 1), ("kotilampo", 1), ("kurssit", 1), ("kissa", 1),
        ("arvonnat", 2), ("nimipaivat", 1), ("uutiset", 2), ("synttarit", 1)]
    assert [(r, s, l) for _, r, s, l in pakkaa(OLETUS)] == [
        (0, 0, 2), (0, 2, 1), (1, 0, 1), (1, 1, 1), (1, 2, 1), (2, 0, 2), (2, 2, 1), (3, 0, 2), (3, 2, 1)]


def test_pakkaus_siirtaa_liian_leven_seuraavalle_riville():
    p = [Paikka("a", "saa", 2), Paikka("b", "saa", 2), Paikka("c", "saa", 3), Paikka("d", "saa", 1)]
    assert [(r, s, l) for _, r, s, l in pakkaa(p)] == [(0, 0, 2), (1, 0, 2), (2, 0, 3), (3, 0, 1)]


def test_siirra_ennen_ja_loppuun():
    p = [Paikka(i, "saa") for i in "abcd"]
    assert ids(siirra(p, "d", "b")) == ["a", "d", "b", "c"]
    assert ids(siirra(p, "a", None)) == ["b", "c", "d", "a"]
    assert ids(siirra(p, "b", "b")) == ["a", "b", "c", "d"]
    assert ids(p) == ["a", "b", "c", "d"]  # alkuperäinen ei muutu


def test_uusi_id_ei_tormaa():
    p = [Paikka("hsl", "hsl"), Paikka("hsl-2", "hsl")]
    assert uusi_id(p, "hsl") == "hsl-3"
    assert uusi_id(p, "nakyma:sahko") == "nakyma:sahko"


def test_json_edestakaisin_ja_rikkinainen_palauttaa_oletuksen():
    p = [Paikka("hsl-2", "hsl", 3, "korkea", {"pysakki": "Pasila"}), Paikka("nakyma:sahko", "nakyma:sahko", 2)]
    assert lue_json(tallenna_json(p)) == p
    assert lue_json("") == OLETUS
    assert lue_json("{rikki") == OLETUS
    assert lue_json(json.dumps([{"id": "x", "tyyppi": "tuntematon"}])) == []  # tuntemattomat pudotetaan
    assert lue_json(json.dumps([{"id": "x", "tyyppi": "saa", "leveys": 9}]))[0].leveys == 3


def test_luettelossa_kaikki_valikon_nakymat_ja_valilehdet():
    tunnukset = {o.tunnus for o in ominaisuudet()}
    for odotettu in ("lampo", "saa", "sahko", "kurssit", "liikenne/hsl", "liikenne/hairiot", "liikenne/tiet", "liikenne/junat",
                     "liikenne/meri", "alko/hinta", "alko/annos", "arvonnat", "tilannehuone/uusimmat", "tilannehuone/halytykset",
                     "tilannehuone/haku", "uutiset", "leffat", "trackmania/uutiset", "trackmania/paivitykset", "nimet/nimipaiva",
                     "nimet/etunimet", "nimet/sukunimet", "kalenteri", "uni", "savu"):
        assert odotettu in tunnukset, odotettu
    # valikko rakentuu samasta luettelosta: jokainen ominaisuus kuuluu täsmälleen yhteen valikon kohtaan
    valikon = [t for _, _, _, osat in valikko() for t in osat]
    assert sorted(valikon) == sorted(tunnukset)
    assert set(VALMIIT) == {"hsl", "saa", "kotilampo", "kurssit", "nimipaivat", "synttarit", "arvonnat", "uutiset", "kissa"}
