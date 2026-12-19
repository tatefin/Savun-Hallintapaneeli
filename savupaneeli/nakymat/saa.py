"""Sää-haku: nykyinen sää ja tämän päivän tuntiennuste."""
from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton

from .. import teemat
from ..kieli import _
from ..ruudut.saa import SaaRuutu
from .graafit import Graafi
from .yleiset import Perusnakyma


class SaaNakyma(Perusnakyma):
    def __init__(self, asiakas, asetukset, parent=None):
        super().__init__(asiakas, parent)
        rivi = QHBoxLayout()
        self.paikkakunta = QLineEdit(asetukset().paikkakunta)
        self.paikkakunta.setPlaceholderText(_("Paikkakunta"))
        self.paikkakunta.returnPressed.connect(self.paivita)
        b = QPushButton(_("Hae"))
        b.clicked.connect(self.paivita)
        rivi.addWidget(self.paikkakunta, 1)
        rivi.addWidget(b)
        self.ulko.addLayout(rivi)
        self.ruutu = SaaRuutu()
        self.ulko.addWidget(self.ruutu)
        self.graafi = Graafi(aika_akseli=True)
        self.graafi.setLabel("left", "°C")
        self.graafi.setMinimumHeight(260)
        self.ulko.addWidget(self.graafi, 1)
        self.ulko.addWidget(self.viesti)

    def paivita(self) -> None:
        p = self.paikkakunta.text().strip()
        if p:
            self.hae("saa", {"paikkakunta": p}, self._nayta)

    def _nayta(self, d) -> None:
        self.ruutu.aseta_data(d)
        self.graafi.clear()
        tunnit = d.get("tunnit") or []
        self.graafi.plot([h["ts"] for h in tunnit], [h["lampo"] for h in tunnit],
                         pen=pg.mkPen(teemat.nykyinen().korostus, width=2), symbol="o", symbolSize=5,
                         symbolBrush=teemat.nykyinen().korostus)
