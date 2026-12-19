"""Kämpän lämpötila (OmaSATO) ja 7 vrk:n minigraafi."""
from __future__ import annotations

import pyqtgraph as pg

from .. import teemat
from ..kieli import _
from ..muotoilu import helsinki, luku
from .pohja import Ruutu, label


class KotiLampoRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("Kämppä"), "house", parent)
        self.graafi = pg.PlotWidget()
        self.graafi.setBackground(None)
        self.graafi.setStyleSheet("background: transparent; border: none;")
        self.graafi.setMinimumHeight(70)
        self.graafi.setMaximumHeight(110)
        self.graafi.hideAxis("left")
        self.graafi.hideAxis("bottom")
        self.graafi.setMouseEnabled(False, False)
        self.graafi.hideButtons()
        self.graafi.setMenuEnabled(False)
        self.kayra = self.graafi.plot([], [])
        self.runko.insertWidget(1, self.graafi)
        teemat.muutos.teema_vaihtui.connect(self._kyna)
        self._kyna()

    def _kyna(self, *_) -> None:
        self.kayra.setPen(pg.mkPen(teemat.nykyinen().korostus, width=2))

    def piirra(self, d) -> None:
        nyt = d["nyt"]
        self.sisalto.addWidget(label(f"{luku(nyt['arvo'], 1)} °C", "Iso"))
        self.sisalto.addWidget(label(_("mitattu {aika}").format(aika=helsinki(nyt["ts"]).strftime("%d.%m. %H:%M")), "Toissijainen"))
        pisteet = d.get("pisteet") or []
        self.kayra.setData([p["ts"] for p in pisteet], [p["arvo"] for p in pisteet])
