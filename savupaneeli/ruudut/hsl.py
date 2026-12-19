"""HSL-pysäkin seuraavat lähdöt."""
from __future__ import annotations

import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QGridLayout, QWidget

from ..kieli import _
from ..muotoilu import minuutteja
from .pohja import Ruutu, label


class HslRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("HSL · lähdöt"), "bus", parent)
        self.rivit: list = []
        self._data: list | None = None
        self._ajastin = QTimer(self)
        self._ajastin.timeout.connect(lambda: self._data is not None and self.aseta_data(self._data))
        self._ajastin.start(15000)  # "2 min" -> "1 min" ilman uutta hakua

    def piirra(self, data, nyt: float | None = None) -> None:
        self._data = data
        nyt = time.time() if nyt is None else nyt
        tulevat = [l for l in (data or []) if l.get("hetki", 0) >= nyt - 30]
        self.rivit = []
        if not tulevat:
            self.sisalto.addWidget(label(_("Ei lähtöjä"), "Toissijainen"))
            return
        ruudukko_w = QWidget()
        g = QGridLayout(ruudukko_w)
        g.setContentsMargins(0, 0, 0, 0)
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(3)
        for i, l in enumerate(tulevat[:6]):
            rivi = (label(l.get("linja", "?"), "Linja"), label(l.get("suunta", "")), label(minuutteja(l["hetki"], nyt)))
            for s, w in enumerate(rivi):
                w.setToolTip(l.get("pysakki", ""))
                g.addWidget(w, i, s)
            self.rivit.append(rivi)
        g.setColumnStretch(1, 1)
        self.sisalto.addWidget(ruudukko_w)
