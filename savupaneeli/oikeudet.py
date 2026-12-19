"""Mitä API-avaimella saa näyttää: rooli (omistaja/kayttaja) ja palvelinten ominaisuudet savu-api:n mina-reitiltä.

Rajapinta rajaa datan itse; tämä vain piilottaa näkymät ja ruudut, jotka eivät toimisi avaimella.
Tunnukset ovat etusivun Paikka.tyyppi-muodossa: valmisruutu ("kotilampo") tai "nakyma:<luettelotunnus>".
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Vain omistajalle (kämpän lämpö, savu-palvelimen tila ja webkamera).
OMISTAJAN = {"kotilampo", "nakyma:lampo", "nakyma:savu"}

# Tunnus → botin palvelinkohtainen feature-avain (config.js DEFAULT_FEATURES). Puuttuva = aina sallittu.
FEATURE = {
    "hsl": "hsl.pysakki", "saa": "saa", "kurssit": "osake", "nimipaivat": "nimipäivät",
    "synttarit": "synttarit", "arvonnat": "lotto", "uutiset": "uutiset.uusimmat",
    "nakyma:saa": "saa", "nakyma:sahko": "sahko", "nakyma:kurssit": "osake",
    "nakyma:liikenne/hsl": "hsl.pysakki", "nakyma:liikenne/hairiot": "hsl.hairiot",
    "nakyma:liikenne/tiet": "liikenne.tie", "nakyma:liikenne/junat": "liikenne.juna",
    "nakyma:liikenne/meri": "liikenne.meri",
    "nakyma:alko/hinta": "alko.halvinhinta", "nakyma:alko/annos": "alko.halvinannos",
    "nakyma:arvonnat": "lotto",
    "nakyma:tilannehuone/uusimmat": "th", "nakyma:tilannehuone/halytykset": "th", "nakyma:tilannehuone/haku": "th",
    "nakyma:uutiset": "uutiset.uusimmat", "nakyma:leffat": "leffat",
    "nakyma:trackmania/uutiset": "tm", "nakyma:trackmania/paivitykset": "tm",
    "nakyma:nimet/nimipaiva": "nimipaiva", "nakyma:nimet/etunimet": "nimihaku", "nakyma:nimet/sukunimet": "nimihaku",
    "nakyma:uni": "uni",
}


@dataclass
class Oikeudet:
    # Oletus = kaikki näkyy: ennen kuin mina-vastaus tulee, ja vanhaa palvelinta vastaan (ei mina-reittiä).
    rooli: str = "omistaja"
    guildit: list[dict] = field(default_factory=list)

    def ominaisuudet(self, guild: str) -> dict:
        return next((g.get("ominaisuudet") or {} for g in self.guildit if g.get("id") == guild), {})

    def sallittu(self, tunnus: str, guild: str) -> bool:
        if tunnus in OMISTAJAN and self.rooli != "omistaja":
            return False
        avain = FEATURE.get(tunnus)
        return avain is None or self.ominaisuudet(guild).get(avain, True) is not False

    def oma_guild(self, nykyinen: str) -> str:
        """Nykyinen palvelinvalinta, jos se on avaimen palvelimissa; muuten ensimmäinen oma (tai ennallaan)."""
        ids = [g.get("id") for g in self.guildit]
        if not ids or nykyinen in ids or self.rooli == "omistaja" and nykyinen:
            return nykyinen
        return ids[0]


def oikeudet_vastauksesta(data) -> Oikeudet:
    if not isinstance(data, dict):
        return Oikeudet()
    rooli = data.get("rooli") if data.get("rooli") in ("omistaja", "kayttaja") else "kayttaja"
    guildit = [g for g in (data.get("guildit") or []) if isinstance(g, dict) and g.get("id")]
    return Oikeudet(rooli, guildit)
