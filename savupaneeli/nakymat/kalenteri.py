"""Kalenteri: liputuspäivä, nimipäivät tänään ja laskurit (joulu, juhannus, mukautetut)."""
from __future__ import annotations

import time

from PySide6.QtWidgets import QGridLayout, QWidget

from ..kieli import _
from ..muotoilu import helsinki
from ..ruudut.pohja import Ruutu, label
from .yleiset import Perusnakyma


def jaljella(kohde: float, nyt: float) -> str:
    s = max(0, int(kohde - nyt))
    pv, h = s // 86400, (s % 86400) // 3600
    return _("{pv} pv {h} h").format(pv=pv, h=h) if pv else f"{h} h {(s % 3600) // 60} min"


class _Lista(Ruutu):
    def piirra(self, rivit) -> None:
        if not rivit:
            self.sisalto.addWidget(label("–", "Toissijainen"))
        for r in rivit:
            self.sisalto.addWidget(label(r, sana=True))


class KalenteriNakyma(Perusnakyma):
    def __init__(self, asiakas, asetukset, parent=None):
        super().__init__(asiakas, parent)
        self.asetukset = asetukset
        w = QWidget()
        g = QGridLayout(w)
        g.setSpacing(18)
        self.liputus = _Lista(_("Liputuspäivä"), "flag")
        self.nimet = _Lista(_("Nimipäivät tänään"), "calendar-heart")
        self.laskurit = _Lista(_("Laskurit"), "timer")
        g.addWidget(self.liputus, 0, 0)
        g.addWidget(self.nimet, 0, 1)
        g.addWidget(self.laskurit, 1, 0, 1, 2)
        self.ulko.addWidget(w)
        self.ulko.addStretch(1)
        self.ulko.addWidget(self.viesti)

    def paivita(self) -> None:
        self.hae("liputus", {}, lambda d: self.liputus.aseta_data([d["liputus"]] if d.get("liputus") else [_("Ei liputuspäivää tänään")]))
        self.hae("nimipaivat", {}, lambda d: self.nimet.aseta_data([", ".join(d.get("nimet", []))] if d.get("nimet") else []))
        guild = self.asetukset().guild
        if guild:
            self.hae("laskurit", {"guild": guild}, self._laskurit)
        else:
            self.laskurit.aseta_data([_("Valitse Discord-palvelin asetuksista nähdäksesi laskurit")])

    def _laskurit(self, lista) -> None:
        nyt = time.time()
        self.laskurit.aseta_data([f"<b>{l['nimi']}</b> · {helsinki(l['kohde']).strftime('%d.%m.%Y %H:%M')} · {jaljella(l['kohde'], nyt)}"
                                  for l in sorted(lista, key=lambda l: l["kohde"]) if l["kohde"] > nyt])
