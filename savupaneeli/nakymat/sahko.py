"""Sähkön hinta: tänään, huomenna (pylväät tunneittain) ja kuukausivertailu."""
from __future__ import annotations

from datetime import datetime

import pyqtgraph as pg
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QPushButton

from .. import teemat
from ..kieli import N_, _
from ..muotoilu import luku
from .graafit import Graafi
from .yleiset import Perusnakyma

NAKYMAT = [("tanaan", N_("Tänään")), ("huomenna", N_("Huomenna")), ("kuukausi", N_("Kuukausivertailu"))]


def snt(x) -> str:
    return f"{luku(float(x), 2)} c/kWh"


class SahkoNakyma(Perusnakyma):
    def __init__(self, asiakas, parent=None):
        super().__init__(asiakas, parent)
        rivi = QHBoxLayout()
        self.ryhma = QButtonGroup(self)
        for i, (avain, teksti) in enumerate(NAKYMAT):
            b = QPushButton(_(teksti))
            b.setCheckable(True)
            b.setChecked(i == 0)
            self.ryhma.addButton(b, i)
            rivi.addWidget(b)
        self.ryhma.idClicked.connect(lambda *_: self.paivita())
        rivi.addStretch(1)
        self.ulko.addLayout(rivi)
        self.yhteenveto = QLabel("")
        self.yhteenveto.setObjectName("Iso")
        self.lisatieto = QLabel("")
        self.ulko.addWidget(self.yhteenveto)
        self.ulko.addWidget(self.lisatieto)
        self.graafi = Graafi()
        self.graafi.setLabel("left", "c/kWh")
        self.ulko.addWidget(self.graafi, 1)
        self.ulko.addWidget(self.viesti)
        self.pylvaat: pg.BarGraphItem | None = None

    def nakyma(self) -> str:
        return NAKYMAT[max(0, self.ryhma.checkedId())][0]

    def paivita(self) -> None:
        n = self.nakyma()
        self.hae("sahko", {"nakyma": n}, self._kuukausi if n == "kuukausi" else self._tunnit)

    def _tyhjenna(self) -> None:
        self.graafi.clear()
        self.pylvaat = None

    def _tunnit(self, d) -> None:
        self._tyhjenna()
        t = teemat.nykyinen()
        hinnat = d.get("kaikki") or d.get("prices") or []
        x = [int(str(h.get("time", i))[:2]) if str(h.get("time", "")).isdigit() or len(str(h.get("time", ""))) >= 2 else i
             for i, h in enumerate(hinnat)]
        y = [float(h["price"]) for h in hinnat]
        if not y:  # esim. huomisen hinnat ennen julkaisua (pyqtgraph ei piirrä tyhjää pylväsjoukkoa)
            self.yhteenveto.setText(_("Hintoja ei ole vielä julkaistu"))
            self.lisatieto.setText("")
            return
        halvin = min(range(len(y)), key=y.__getitem__) if y else -1
        kallein = max(range(len(y)), key=y.__getitem__) if y else -1
        tunti = datetime.now().hour if self.nakyma() == "tanaan" else -1
        harjat = [pg.mkBrush(t.nousu if i == halvin else t.lasku if i == kallein else t.valittu if x[i] == tunti else t.korostus)
                  for i in range(len(y))]
        self.pylvaat = pg.BarGraphItem(x=x, height=y, width=0.8, brushes=harjat, pens=[pg.mkPen(None)] * len(y))
        self.graafi.addItem(self.pylvaat)
        self.graafi.getAxis("bottom").setTicks([[(h, f"{h:02d}") for h in range(0, 24, 2)]])
        hv, kl = d.get("halvin", {}), d.get("kallein", {})
        self.yhteenveto.setText(_("keskihinta {hinta}").format(hinta=snt(d.get('keski', 0))))
        self.lisatieto.setText(_("Halvin klo {klo}: {hinta}").format(klo=hv.get('time', '?'), hinta=snt(hv.get('price', 0))) + "   ·   "
                               + _("Kallein klo {klo}: {hinta}").format(klo=kl.get('time', '?'), hinta=snt(kl.get('price', 0))) + "   ·   "
                               + _("hinnat sis. ALV"))

    def _kuukausi(self, d) -> None:
        self._tyhjenna()
        t = teemat.nykyinen()
        self.graafi.addLegend(offset=(10, 10))
        for kk, vari in ((d["viimeKk"], t.toissijainen), (d["tamaKk"], t.korostus)):
            p = kk.get("paivittain", [])
            self.graafi.plot([q["paiva"] for q in p], [q["keski"] for q in p], pen=pg.mkPen(vari, width=2), name=kk["nimi"])
        tk, vk = d["tamaKk"], d["viimeKk"]
        muutos = (tk["keski"] - vk["keski"]) / vk["keski"] * 100 if vk["keski"] else 0
        self.yhteenveto.setText(f"{tk['nimi']}: {snt(tk['keski'])}")
        self.lisatieto.setText(f"{vk['nimi']}: {snt(vk['keski'])}   ·   "
                               + _("muutos {muutos} %").format(muutos=('+' if muutos >= 0 else '') + luku(muutos, 1)) + "   ·   "
                               + _("ensimmäiset {n} päivää molemmista").format(n=d.get('paivia', '?')))
