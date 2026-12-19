"""Sää ja lämpötila valitulta paikkakunnalta."""
from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout

from ..ikonit import saaikoni
from ..kieli import _
from ..muotoilu import luku
from .pohja import Ruutu, kuvake, label


class SaaRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("Sää"), "sun", parent)

    def piirra(self, d) -> None:
        self.aseta_otsikko(_("Sää · {paikka}").format(paikka=d.get("paikka", "")))
        rivi = QHBoxLayout()
        rivi.setSpacing(10)
        rivi.addWidget(kuvake(saaikoni(d.get("koodi"), d.get("paiva", True)), 40))
        rivi.addWidget(label(f"{luku(d['lampo'], 1)} °C", "Iso"))
        rivi.addStretch(1)
        self.sisalto.addLayout(rivi)
        self.sisalto.addWidget(label(d.get("kuvaus", ""), sana=True))
        osat = []
        if d.get("tuntuu") is not None:
            osat.append(_("tuntuu {lampo} °C").format(lampo=luku(d["tuntuu"], 0)))
        if d.get("tuuliMs") is not None:
            osat.append(_("tuuli {nopeus} m/s").format(nopeus=luku(d["tuuliMs"], 1)))
        if d.get("min") is not None and d.get("max") is not None:
            osat.append(f"{luku(d['min'], 0)}…{luku(d['max'], 0)} °C")
        self.sisalto.addWidget(label(" · ".join(osat), "Toissijainen", sana=True))
