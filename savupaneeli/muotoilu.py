"""Luku- ja aikamuotoilu: desimaalipilkku suomeksi ja ruotsiksi, piste englanniksi."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from . import kieli
from .kieli import _

HELSINKI = ZoneInfo("Europe/Helsinki")
OHUT = "\u202f"   # tuhaterotin
MIINUS = "\u2212"


def helsinki(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, HELSINKI)


def luku(x: float, des: int = 1) -> str:
    teksti = f"{abs(x):,.{des}f}".replace(",", OHUT)
    if kieli.nykyinen() != "en":
        teksti = teksti.replace(".", ",")
    return (MIINUS if x < 0 and float(f"{abs(x):.{des}f}") != 0 else "") + teksti


def euro(x: float) -> str:
    return f"{luku(x, 2)}\u00a0€"


def minuutteja(hetki: float, nyt: float) -> str:
    """Lähtöaika: 'nyt' alle minuutin päästä, 'N min' alle 10 min, muuten kellonaika."""
    ero = hetki - nyt
    if ero < 60:
        return _("nyt")
    if ero < 600:
        return f"{int(ero // 60)} min"
    return helsinki(hetki).strftime("%H:%M")
