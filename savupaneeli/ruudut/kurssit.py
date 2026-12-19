"""BTC, ETH ja valitut osakkeet."""
from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QWidget

from .. import teemat
from ..kieli import _
from ..muotoilu import luku
from .pohja import Ruutu, kuvake, label

SYMBOLI = {"USD": "$", "EUR": "€", "SEK": "kr", "GBP": "£"}


def hinta_teksti(hinta: float, valuutta: str | None) -> str:
    des = 2 if abs(hinta) < 100 else 0
    return f"{luku(hinta, des)}\u00a0{SYMBOLI.get(valuutta or '', valuutta or '')}".rstrip()


class KurssiRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("Kurssit"), "bitcoin", parent)
        self.rivit: list[dict] = []

    def piirra(self, data) -> None:
        self.rivit = []
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 0, 0, 0)
        g.setHorizontalSpacing(10)
        t = teemat.nykyinen()
        for i, k in enumerate(data or []):
            nimi = k.get("ticker", "?").replace("-USD", "")
            if k.get("virhe"):
                g.addWidget(label(nimi, "Linja"), i, 0)
                g.addWidget(label(k["virhe"], "Toissijainen"), i, 1, 1, 3)
                self.rivit.append({"ticker": k.get("ticker"), "ikoni": None})
                continue
            nousu = (k.get("muutos") or 0) >= 0
            ikoni = "trending-up" if nousu else "trending-down"
            ik = kuvake(ikoni, 16, t.nousu if nousu else t.lasku)
            ik.setProperty("ikoni_vari", t.nousu if nousu else t.lasku)
            nl = label(nimi, "Linja")
            nl.setToolTip(k.get("nimi", ""))
            g.addWidget(nl, i, 0)
            g.addWidget(label(hinta_teksti(k["hinta"], k.get("valuutta"))), i, 1)
            g.addWidget(ik, i, 2)
            pros = k.get("muutosProsentti") or 0
            g.addWidget(label(f"{'+' if pros >= 0 else ''}{luku(pros, 1)} %", "Nousu" if nousu else "Lasku"), i, 3)
            self.rivit.append({"ticker": k.get("ticker"), "ikoni": ikoni})
        g.setColumnStretch(1, 1)
        self.sisalto.addWidget(w)
