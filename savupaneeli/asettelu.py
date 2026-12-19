"""Etusivun asettelu: ruutujen järjestys, leveys (1–3 saraketta), korkeus ja ruutukohtaiset asetukset.

Puhdasta logiikkaa ilman Qt-widgettejä; tallennetaan QSettingsiin JSONina avaimella "etusivu".
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, replace

SARAKKEET = 3
KORKEUDET = {"matala": 260, "normaali": 380, "korkea": 560}
QSETTINGS_AVAIN = "etusivu"


@dataclass
class Paikka:
    id: str
    tyyppi: str                     # VALMIIT-avain tai "nakyma:<ominaisuus>"
    leveys: int = 1
    korkeus: str = "normaali"       # vain upotetuille näkymille
    asetukset: dict = field(default_factory=dict)


OLETUS: list[Paikka] = [
    Paikka("hsl", "hsl", 2), Paikka("saa", "saa"), Paikka("kotilampo", "kotilampo"), Paikka("kurssit", "kurssit"),
    Paikka("kissa", "kissa"), Paikka("arvonnat", "arvonnat", 2), Paikka("nimipaivat", "nimipaivat"),
    Paikka("uutiset", "uutiset", 2), Paikka("synttarit", "synttarit"),
]


def oletus() -> list[Paikka]:
    return [replace(p, asetukset=dict(p.asetukset)) for p in OLETUS]


def pakkaa(paikat: list[Paikka], sarakkeet: int = SARAKKEET) -> list[tuple[Paikka, int, int, int]]:
    """Järjestyksessä vasemmalta oikealle; ruutu joka ei mahdu riville alkaa seuraavalta."""
    tulos, rivi, sarake = [], 0, 0
    for p in paikat:
        lev = max(1, min(sarakkeet, p.leveys))
        if sarake + lev > sarakkeet:
            rivi, sarake = rivi + 1, 0
        tulos.append((p, rivi, sarake, lev))
        sarake += lev
        if sarake >= sarakkeet:
            rivi, sarake = rivi + 1, 0
    return tulos


def siirra(paikat: list[Paikka], id: str, ennen: str | None) -> list[Paikka]:
    """Siirtää ruudun `id` ruudun `ennen` eteen (None = loppuun). Palauttaa uuden listan."""
    if id == ennen:
        return list(paikat)
    siirrettava = next((p for p in paikat if p.id == id), None)
    if siirrettava is None:
        return list(paikat)
    muut = [p for p in paikat if p.id != id]
    i = next((n for n, p in enumerate(muut) if p.id == ennen), len(muut))
    return muut[:i] + [siirrettava] + muut[i:]


def uusi_id(paikat: list[Paikka], tyyppi: str) -> str:
    olemassa = {p.id for p in paikat}
    if tyyppi not in olemassa:
        return tyyppi
    n = 2
    while f"{tyyppi}-{n}" in olemassa:
        n += 1
    return f"{tyyppi}-{n}"


def tunnettu(tyyppi: str) -> bool:
    from .luettelo import VALMIIT, ominaisuus
    if tyyppi.startswith("nakyma:"):
        return ominaisuus(tyyppi.removeprefix("nakyma:")) is not None
    return tyyppi in VALMIIT


def tallenna_json(paikat: list[Paikka]) -> str:
    return json.dumps([asdict(p) for p in paikat], ensure_ascii=False)


def lue_json(teksti: str | None) -> list[Paikka]:
    """Rikkinäinen tai puuttuva tallenne → oletus; tuntemattomat ruututyypit pudotetaan."""
    if not teksti:
        return oletus()
    try:
        data = json.loads(teksti)
        if not isinstance(data, list):
            return oletus()
        paikat = []
        for d in data:
            if not isinstance(d, dict) or not tunnettu(str(d.get("tyyppi", ""))):
                continue
            paikat.append(Paikka(
                id=str(d.get("id") or d["tyyppi"]), tyyppi=str(d["tyyppi"]),
                leveys=max(1, min(SARAKKEET, int(d.get("leveys", 1)))),
                korkeus=d.get("korkeus") if d.get("korkeus") in KORKEUDET else "normaali",
                asetukset=d.get("asetukset") if isinstance(d.get("asetukset"), dict) else {}))
        return paikat
    except (ValueError, TypeError, KeyError):
        return oletus()


def lue_asettelu() -> list[Paikka]:
    from .asetukset import _qsettings
    return lue_json(_qsettings().value(QSETTINGS_AVAIN, None))


def tallenna_asettelu(paikat: list[Paikka]) -> None:
    from .asetukset import _qsettings
    s = _qsettings()
    s.setValue(QSETTINGS_AVAIN, tallenna_json(paikat))
    s.sync()
