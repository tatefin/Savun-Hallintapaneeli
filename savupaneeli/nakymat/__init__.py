"""Valikon näkymät. rekisteroi_nakymat lisää kaikki muut kuin etusivun pääikkunaan luettelon mukaan."""
from __future__ import annotations


def rekisteroi_nakymat(ikkuna) -> None:
    from ..luettelo import ominaisuus, valikko
    from .yleiset import Valilehdet

    a = ikkuna.asiakas
    asetukset = lambda: ikkuna.asetukset  # noqa: E731
    for tunnus, otsikko, ikoni, osat in valikko():
        oms = [ominaisuus(t) for t in osat]
        if len(oms) == 1:
            w = oms[0].tehdas(a, asetukset)
        else:
            w = Valilehdet([(o.otsikko, o.tehdas(a, asetukset)) for o in oms])
        ikkuna.lisaa_nakyma(tunnus, otsikko, ikoni, w, osat=list(osat))
