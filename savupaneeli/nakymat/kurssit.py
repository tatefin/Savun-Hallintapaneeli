"""Kurssihaku: osake tai kryptovaluutta, aikaväli ja graafi."""
from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton

from .. import teemat
from ..kieli import N_, _
from ..muotoilu import luku
from ..ruudut.kurssit import hinta_teksti
from .graafit import Graafi
from .yleiset import Perusnakyma

AIKAVALIT = [("5d", N_("1 viikko")), ("1mo", N_("1 kuukausi")), ("3mo", N_("3 kuukautta")), ("1y", N_("1 vuosi")), ("5y", N_("5 vuotta"))]


def nayttaa_tickerilta(teksti: str) -> bool:
    return teksti.isupper() or "-" in teksti or "." in teksti


class KurssiNakyma(Perusnakyma):
    def __init__(self, asiakas, asetukset, parent=None):
        super().__init__(asiakas, parent)
        rivi = QHBoxLayout()
        self.hakukentta = QLineEdit((asetukset().osakkeet or ["BTC-USD"])[0])
        self.hakukentta.setPlaceholderText(_("Ticker tai yhtiön nimi, esim. NOKIA.HE tai Nokia"))
        self.hakukentta.returnPressed.connect(self.paivita)
        self.vali = QComboBox()
        for arvo, teksti in AIKAVALIT:
            self.vali.addItem(_(teksti), arvo)
        self.vali.setCurrentIndex(1)
        self.vali.currentIndexChanged.connect(lambda *_: self.paivita())
        b = QPushButton(_("Hae"))
        b.clicked.connect(self.paivita)
        rivi.addWidget(self.hakukentta, 1)
        rivi.addWidget(self.vali)
        rivi.addWidget(b)
        self.ulko.addLayout(rivi)
        self.otsikko = QLabel("")
        self.otsikko.setObjectName("Iso")
        self.muutos = QLabel("")
        self.ulko.addWidget(self.otsikko)
        self.ulko.addWidget(self.muutos)
        self.graafi = Graafi(aika_akseli=True)
        self.ulko.addWidget(self.graafi, 1)
        self.ulko.addWidget(self.viesti)

    def paivita(self) -> None:
        teksti = self.hakukentta.text().strip()
        if not teksti:
            return
        if nayttaa_tickerilta(teksti):
            self._hae_kurssi(teksti)
        else:
            self.hae("kurssi/haku", {"q": teksti}, lambda d: self._hae_kurssi(d["ticker"]))

    def _hae_kurssi(self, ticker: str) -> None:
        self.hae("kurssi", {"ticker": ticker, "aikavali": self.vali.currentData()}, self._nayta)

    def _nayta(self, d) -> None:
        t = teemat.nykyinen()
        nousu = (d.get("muutos") or 0) >= 0
        self.otsikko.setText(f"{d.get('nimi', '')} · {hinta_teksti(d['hinta'], d.get('valuutta'))}")
        self.muutos.setObjectName("Nousu" if nousu else "Lasku")
        self.muutos.setText(_("{muutos} % valitulla aikavälillä ({ticker})").format(muutos=('+' if nousu else '') + luku(d.get('muutosProsentti') or 0, 1), ticker=d.get('ticker', '')))
        self.muutos.style().unpolish(self.muutos)
        self.muutos.style().polish(self.muutos)
        self.graafi.clear()
        p = d.get("pisteet") or []
        self.graafi.plot([q["pvm"] for q in p], [q["hinta"] for q in p], pen=pg.mkPen(t.nousu if nousu else t.lasku, width=2))
