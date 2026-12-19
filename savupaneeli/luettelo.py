"""Kaikki sovelluksen ominaisuudet yhdessä luettelossa.

Sama luettelo rakentaa vasemman valikon (välilehtineen) ja etusivun "Lisää ruutu" -valikon: jokainen
näkymä ja jokainen välilehti on oma ominaisuutensa, jonka voi upottaa etusivulle omana kopionaan.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PySide6.QtWidgets import QWidget

from .kieli import N_, _

# Etusivun tiiviit valmisruudut: tyyppi → (nimi, ikoni)
VALMIIT: dict[str, tuple[str, str]] = {   # nimi on lähdeteksti: näytä _(nimi)
    "hsl": (N_("HSL-lähdöt"), "bus"), "saa": (N_("Sää"), "cloud-sun"), "kotilampo": (N_("Kämpän lämpö"), "house"),
    "kurssit": (N_("Kurssit"), "bitcoin"), "nimipaivat": (N_("Nimipäivät tänään"), "calendar-heart"),
    "synttarit": (N_("Synttärit"), "cake"), "arvonnat": (N_("Lotto ja Eurojackpot"), "ticket"),
    "uutiset": (N_("Uusimmat uutiset"), "newspaper"), "kissa": (N_("Savu-kissa"), "cpu"),
}


@dataclass(frozen=True)
class Ominaisuus:
    tunnus: str
    otsikko_fi: str        # välilehden nimi (tai näkymän nimi, jos ei välilehtiä) — lähdeteksti
    ikoni: str
    ryhma_fi: str          # valikon kohta — lähdeteksti
    tehdas: Callable[..., QWidget]   # tehdas(asiakas, asetukset_fn) → uusi näkymä

    # Luettelo rakennetaan kerran ja välimuistitetaan, joten nimet käännetään vasta näytettäessä.
    @property
    def otsikko(self) -> str:
        return _(self.otsikko_fi)

    @property
    def ryhma(self) -> str:
        return _(self.ryhma_fi)

    @property
    def koko_nimi(self) -> str:
        return self.otsikko if self.otsikko_fi == self.ryhma_fi else f"{self.ryhma} · {self.otsikko}"


def _dvv(d) -> list[dict]:
    """DVV:n nimihaku palauttaa rivit listoina; ListaNakyma lukee sarakkeet indekseillä."""
    if not d.get("found"):
        return []
    return [dict(enumerate(r)) for r in d.get("rivit", [])]


def _pv(s: str) -> str:
    return f"{int(s.split('-')[1])}.{int(s.split('-')[0])}."


def _luo() -> list[tuple[str, str, str, list[tuple[str, str, Callable[..., QWidget]]]]]:
    """[(valikon tunnus, otsikko, ikoni, [(alitunnus, välilehti, tehdas)])]."""
    from .nakymat.arvonnat import ArvontaNakyma
    from .nakymat.kalenteri import KalenteriNakyma
    from .nakymat.kurssit import KurssiNakyma
    from .nakymat.lampo import LampoNakyma
    from .nakymat.saa import SaaNakyma
    from .nakymat.sahko import SahkoNakyma
    from .nakymat.savu import SavuNakyma
    from .nakymat.uni import UniNakyma
    from .nakymat.yleiset import Kentta, ListaNakyma

    L = ListaNakyma
    alko = [(N_("Tuote"), "nimi"), (N_("Hinta (€)"), lambda r: f"{r['hinta']:.2f}".replace(".", ",")), (N_("Tyyppi"), "tyyppi"),
            ("%", "prosentti"), (N_("Litraa"), "litrat")]
    th = [(N_("Päivä"), "paiva"), (N_("Klo"), "kello"), (N_("Kunta"), "kunta"), (N_("Tehtävä"), "otsikko")]
    tm = [(N_("Päivä"), "paiva"), (N_("Otsikko"), "otsikko"), (N_("Kategoriat"), lambda r: ", ".join(r.get("kategoriat") or []))]
    return [
        ("lampo", N_("Lämpöseuranta"), "thermometer", [("", "", lambda a, s: LampoNakyma(a))]),
        ("saa", N_("Sää"), "cloud-sun", [("", "", lambda a, s: SaaNakyma(a, s))]),
        ("sahko", N_("Sähkö"), "zap", [("", "", lambda a, s: SahkoNakyma(a))]),
        ("kurssit", N_("Kurssit"), "chart-line", [("", "", lambda a, s: KurssiNakyma(a, s))]),
        ("liikenne", N_("Liikenne"), "train-front", [
            ("hsl", N_("HSL-pysäkki"), lambda a, s: L(a, "hsl/lahdot", [(N_("Aika"), "aika"), (N_("Linja"), "linja"), (N_("Suunta"), "suunta"), (N_("Pysäkki"), "pysakki")],
                                                  [Kentta("pysakki", N_("Pysäkki"), pakollinen=True, oletus=s().pysakki), Kentta("linja", N_("Linja"))])),
            ("hairiot", N_("HSL-häiriöt"), lambda a, s: L(a, "hsl/hairiot", [(N_("Alkoi"), "alkoi"), (N_("Otsikko"), "otsikko"), (N_("Kuvaus"), "kuvaus")])),
            ("tiet", N_("Tiet"), lambda a, s: L(a, "liikenne/tie", [(N_("Alkoi"), "alkoi"), (N_("Tiedote"), "otsikko"), (N_("Sijainti"), "sijainti")])),
            ("junat", N_("Junat"), lambda a, s: L(a, "liikenne/juna", [(N_("Juna"), "juna"), (N_("Myöhässä (min)"), "myohassa"), (N_("Asema"), "asema")],
                                             ohje=N_("Eniten myöhässä olevat kaukojunat."))),
            ("meri", N_("Meri"), lambda a, s: L(a, "liikenne/meri", [(N_("Alkoi"), "alkoi"), (N_("Turvalaite"), "nimi"), (N_("Vika"), "tyyppi"), (N_("Väylä"), "vayla"), (N_("Alue"), "alue")])),
        ]),
        ("alko", N_("Alko"), "wine", [
            ("hinta", N_("Halvin hinta"), lambda a, s: L(a, "alko", alko, muunna=lambda d: d["halvinHinta"], linkki_avain="linkki")),
            ("annos", N_("Halvin annos"), lambda a, s: L(a, "alko", [(N_("Tuote"), "nimi"), (N_("€/annos"), lambda r: f"{r['hinta']:.2f}".replace(".", ","))] + alko[2:],
                                                    muunna=lambda d: d["halvinAnnos"], linkki_avain="linkki",
                                                    ohje=N_("1 annos = 1,5 cl puhdasta alkoholia. Lähde: juomaan.fi"))),
        ]),
        ("arvonnat", N_("Lotto ja Eurojackpot"), "ticket", [("", "", lambda a, s: ArvontaNakyma(a))]),
        ("tilannehuone", N_("Tilannehuone"), "siren", [
            ("uusimmat", N_("Uusimmat"), lambda a, s: L(a, "th/uusimmat", [(N_("Kunta"), "kunta"), (N_("Otsikko"), "otsikko")], linkki_avain="url")),
            ("halytykset", N_("Hälytykset"), lambda a, s: L(a, "th/lista", th, linkki_avain="url")),
            ("haku", N_("Haku"), lambda a, s: L(a, "th/haku", th + [("km", "km")],
                                            [Kentta("kunta", N_("Paikkakunta"), pakollinen=True), Kentta("km", N_("Säde (km)"), vihje=N_("esim. 20"))],
                                            muunna=lambda d: d["rivit"], linkki_avain="url")),
        ]),
        ("uutiset", N_("Uutiset"), "newspaper", [("", "", lambda a, s: L(
            a, "uutiset", [(N_("Otsikko"), "otsikko")],
            [Kentta("tyyppi", N_("Lista"), valinnat=[("uusimmat", N_("Uusimmat")), ("luetuimmat", N_("Luetuimmat"))], oletus="uusimmat")],
            linkki_avain="linkki", ohje=N_("Lähde: Ampparit")))]),
        ("leffat", N_("TV-elokuvat"), "film", [("", "", lambda a, s: L(
            a, "leffat", [(N_("Aika"), "aika"), (N_("Kanava"), "kanava"), (N_("Elokuva"), "nimi")],
            [Kentta("milloin", N_("Päivä"), valinnat=[("tanaan", N_("Tänään")), ("huomenna", N_("Huomenna"))], oletus="tanaan")]))]),
        ("trackmania", N_("Trackmania"), "gamepad-2", [
            ("uutiset", N_("Uutiset"), lambda a, s: L(a, "tm/uutiset", tm, muunna=lambda d: d["uutiset"], linkki_avain="url")),
            ("paivitykset", N_("Päivitykset"), lambda a, s: L(a, "tm/uutiset", tm, muunna=lambda d: d["paivitykset"], linkki_avain="url")),
        ]),
        ("nimet", N_("Nimet"), "user-search", [
            ("nimipaiva", N_("Nimipäivä"), lambda a, s: L(a, "nimipaiva", [
                (N_("Nimi"), "nimi"), (N_("Nimipäivä"), lambda r: ", ".join(_pv(p) for p in r["paivat"])),
                (N_("Seuraava"), lambda r: _("{pv} ({n} pv)").format(pv=_pv(r['seuraava']), n=r['paivia']))],
                [Kentta("nimi", N_("Nimi"), pakollinen=True)], muunna=lambda d: [d])),
            ("etunimet", N_("Etunimet (DVV)"), lambda a, s: L(a, "nimihaku/etu", [(N_("Vuodet"), 0), (N_("Miehiä"), 1), (N_("Naisia"), 2), (N_("Yhteensä"), 3)],
                                                         [Kentta("nimi", N_("Etunimi"), pakollinen=True)], muunna=_dvv)),
            ("sukunimet", N_("Sukunimet (DVV)"), lambda a, s: L(a, "nimihaku/suku", [("", 0), (N_("Kaikki"), 1), (N_("Miehet"), 2), (N_("Naiset"), 3), (N_("Suomessa"), 4), (N_("Ulkomailla"), 5)],
                                                           [Kentta("nimi", N_("Sukunimi"), pakollinen=True)], muunna=_dvv)),
        ]),
        ("kalenteri", N_("Kalenteri"), "calendar-heart", [("", "", lambda a, s: KalenteriNakyma(a, s))]),
        ("uni", N_("Uni"), "bed", [("", "", lambda a, s: UniNakyma(a))]),
        ("savu", N_("Savu"), "server", [("", "", lambda a, s: SavuNakyma(a, s))]),
    ]


_VALIMUISTI: list[Ominaisuus] | None = None
_VALIKKO: list[tuple[str, str, str, list[str]]] | None = None


def _rakenna() -> None:
    global _VALIMUISTI, _VALIKKO
    if _VALIMUISTI is not None:
        return
    oms, vk = [], []
    for tunnus, otsikko, ikoni, osat in _luo():
        tunnukset = []
        for ali, valilehti, tehdas in osat:
            t = f"{tunnus}/{ali}" if ali else tunnus
            oms.append(Ominaisuus(t, valilehti or otsikko, ikoni, otsikko, tehdas))
            tunnukset.append(t)
        vk.append((tunnus, otsikko, ikoni, tunnukset))
    _VALIMUISTI, _VALIKKO = oms, vk


def ominaisuudet() -> list[Ominaisuus]:
    _rakenna()
    return list(_VALIMUISTI)


def ominaisuus(tunnus: str) -> Ominaisuus | None:
    return next((o for o in ominaisuudet() if o.tunnus == tunnus), None)


def valikko() -> list[tuple[str, str, str, list[str]]]:
    """[(valikon tunnus, otsikko, ikoni, [ominaisuuksien tunnukset])] — yksi tunnus = suora näkymä, useampi = välilehdet."""
    _rakenna()
    return [(t, _(o), i, osat) for t, o, i, osat in _VALIKKO]
