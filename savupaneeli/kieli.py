"""Käyttöliittymän kieli: suomi (lähdekieli), englanti ja ruotsi.

Lähdetekstit ovat koodissa suomeksi ja kulkevat funktion `_()` kautta; käännökset ovat tiedostoissa
`kaannokset/en.py` ja `kaannokset/sv.py` (avain = suomenkielinen teksti). Moduulitason vakioissa, jotka
lasketaan ennen kuin kieli on asetettu, teksti merkitään `N_()`:llä ja käännetään vasta näytettäessä `_()`:llä.
Kieli asetetaan kerran käynnistyksessä ennen käyttöliittymän rakentamista; vaihto vaatii uudelleenkäynnistyksen.
"""
from __future__ import annotations

KIELET: dict[str, str] = {"fi": "Suomi", "en": "English", "sv": "Svenska"}

_nykyinen = "fi"
_taulu: dict[str, str] = {}


def _lataa(kieli: str) -> dict[str, str]:
    if kieli == "en":
        from .kaannokset.en import KAANNOKSET
        return KAANNOKSET
    if kieli == "sv":
        from .kaannokset.sv import KAANNOKSET
        return KAANNOKSET
    return {}


def jarjestelman_kieli() -> str:
    """Järjestelmän kieli, jos se on tuettu; muuten englanti."""
    from PySide6.QtCore import QLocale
    koodi = QLocale.system().name().split("_")[0].lower()
    return koodi if koodi in KIELET else "en"


def aseta_kieli(kieli: str) -> str:
    """Asettaa kielen ("" = järjestelmän kieli). Palauttaa käytetyn kielikoodin."""
    global _nykyinen, _taulu
    k = kieli if kieli in KIELET else jarjestelman_kieli()
    _nykyinen, _taulu = k, _lataa(k)
    return k


def nykyinen() -> str:
    return _nykyinen


def _(teksti: str) -> str:
    return _taulu.get(teksti, teksti)


def N_(teksti: str) -> str:
    """Merkitsee tekstin käännettäväksi kääntämättä sitä vielä (moduulitason vakiot)."""
    return teksti
