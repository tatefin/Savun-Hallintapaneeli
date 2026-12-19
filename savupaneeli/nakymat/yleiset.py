"""Yleiset näkymäpalikat: hakukentät + taulukko (ListaNakyma) ja välilehdet (Valilehdet)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
                               QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..kieli import _
from ..muotoilu import helsinki
from ..paivitin import Taustahaku


AUTOMAATTI_MS = 300_000


@dataclass
class Kentta:
    nimi: str
    otsikko: str
    pakollinen: bool = False
    valinnat: list[tuple[str, str]] = field(default_factory=list)   # [(arvo, teksti)] → pudotusvalikko
    oletus: str = ""
    vihje: str = ""


def avaa_linkki(url: str) -> None:
    if url:
        QDesktopServices.openUrl(QUrl(url))


class Perusnakyma(QWidget):
    """Taustahaku + viestirivi + avattu/paivita/vaihda_asiakas-rajapinta."""

    def __init__(self, asiakas, parent=None):
        super().__init__(parent)
        self.haku = Taustahaku(asiakas, self)
        self._haettu = False
        self.ulko = QVBoxLayout(self)
        self.ulko.setContentsMargins(18, 18, 18, 18)
        self.ulko.setSpacing(10)
        self.viesti = QLabel("")
        self.viesti.setObjectName("Toissijainen")
        self.viesti.setWordWrap(True)
        # Näkyvissä oleva näkymä päivittyy itsestään 5 min välein.
        self.automaatti = QTimer(self)
        self.automaatti.setInterval(AUTOMAATTI_MS)
        self.automaatti.timeout.connect(self.paivita)

    def avattu(self) -> None:
        if not self._haettu:
            self.paivita()
        self.automaatti.start()

    def showEvent(self, e) -> None:
        if self._haettu:
            self.automaatti.start()
        super().showEvent(e)

    def hideEvent(self, e) -> None:
        self.automaatti.stop()
        super().hideEvent(e)

    def paivita(self) -> None:  # aliluokat
        pass

    def vaihda_asiakas(self, asiakas) -> None:
        self.haku.asiakas = asiakas

    def hae(self, polku: str, params: dict, valmis: Callable[[Any], None]) -> None:
        self._haettu = True
        self.viesti.setText(_("Haetaan…"))

        def ok(data):
            self.viesti.setText(_("Päivitetty {aika}").format(aika=helsinki(__import__('time').time()).strftime('%H:%M')))
            valmis(data)

        self.haku.hae(polku, params, ok, self.viesti.setText)


class ListaNakyma(Perusnakyma):
    def __init__(self, asiakas, polku: str, sarakkeet: list[tuple[str, str | Callable[[dict], Any]]],
                 parametrit: list[Kentta] | None = None, muunna: Callable[[Any], list[dict]] | None = None,
                 linkki_avain: str | None = None, ohje: str = "", parent=None):
        super().__init__(asiakas, parent)
        self.polku, self.sarakkeet, self.muunna, self.linkki_avain = polku, sarakkeet, muunna, linkki_avain
        self.kentat: dict[str, QLineEdit | QComboBox] = {}
        self._pakolliset = [k.nimi for k in (parametrit or []) if k.pakollinen]

        rivi = QHBoxLayout()
        for k in parametrit or []:
            if k.valinnat:
                w = QComboBox()
                for arvo, teksti in k.valinnat:
                    w.addItem(_(teksti), arvo)
                w.setCurrentIndex(max(0, w.findData(k.oletus)))
                w.currentIndexChanged.connect(lambda *_: self.paivita())
            else:
                w = QLineEdit(k.oletus)
                w.setPlaceholderText(_(k.vihje or k.otsikko))
                w.returnPressed.connect(self.paivita)
            rivi.addWidget(QLabel(_(k.otsikko)))
            rivi.addWidget(w)
            self.kentat[k.nimi] = w
        rivi.addStretch(1)
        nappi = QPushButton(_("Hae") if parametrit else _("Päivitä"))
        nappi.clicked.connect(self.paivita)
        rivi.addWidget(nappi)
        self.ulko.addLayout(rivi)
        if ohje:
            o = QLabel(_(ohje))
            o.setObjectName("Toissijainen")
            o.setWordWrap(True)
            self.ulko.addWidget(o)

        self.taulu = QTableWidget(0, len(sarakkeet))
        self.taulu.setHorizontalHeaderLabels([_(s[0]) for s in sarakkeet])
        self.taulu.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.taulu.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.taulu.setAlternatingRowColors(True)
        self.taulu.setWordWrap(True)
        self.taulu.verticalHeader().hide()
        h = self.taulu.horizontalHeader()
        h.setSectionResizeMode(QHeaderView.ResizeToContents)
        h.setStretchLastSection(True)
        self.taulu.cellDoubleClicked.connect(self._avaa)
        self.ulko.addWidget(self.taulu, 1)
        if linkki_avain:
            vihje = QLabel(_("Avaa linkki selaimessa tuplaklikkaamalla riviä."))
            vihje.setObjectName("Toissijainen")
            self.ulko.addWidget(vihje)
        self.ulko.addWidget(self.viesti)
        self._rivit: list[dict] = []

    def parametrit(self) -> dict[str, str]:
        p = {}
        for nimi, w in self.kentat.items():
            p[nimi] = w.currentData() if isinstance(w, QComboBox) else w.text().strip()
        return p

    def paivita(self) -> None:
        p = self.parametrit()
        puuttuvat = [n for n in self._pakolliset if not p.get(n)]
        if puuttuvat:
            self.viesti.setText(_("Täytä hakukenttä ja paina Hae."))
            return
        self.hae(self.polku, p, self.nayta)

    def nayta(self, data: Any) -> None:
        rivit = self.muunna(data) if self.muunna else data
        self._rivit = list(rivit or [])
        self.taulu.setRowCount(len(self._rivit))
        for r, rivi in enumerate(self._rivit):
            for s, (_otsikko, avain) in enumerate(self.sarakkeet):
                arvo = avain(rivi) if callable(avain) else rivi.get(avain, "")
                item = QTableWidgetItem("" if arvo is None else str(arvo))
                item.setToolTip(item.text())
                self.taulu.setItem(r, s, item)
        self.taulu.resizeRowsToContents()
        if not self._rivit:
            self.viesti.setText(_("Ei tuloksia."))

    def _avaa(self, rivi: int, _sarake: int) -> None:
        if self.linkki_avain and 0 <= rivi < len(self._rivit):
            avaa_linkki(self._rivit[rivi].get(self.linkki_avain, ""))


class Valilehdet(QTabWidget):
    """Välilehdet näkymille; avattu/paivita/vaihda_asiakas välitetään."""

    def __init__(self, valilehdet: list[tuple[str, QWidget]], parent=None):
        super().__init__(parent)
        for otsikko, w in valilehdet:
            self.addTab(w, otsikko)
        self.currentChanged.connect(lambda *_: self.avattu())

    def avattu(self) -> None:
        w = self.currentWidget()
        if hasattr(w, "avattu"):
            w.avattu()

    def paivita(self) -> None:
        w = self.currentWidget()
        if hasattr(w, "paivita"):
            w.paivita()

    def vaihda_asiakas(self, asiakas) -> None:
        for i in range(self.count()):
            w = self.widget(i)
            if hasattr(w, "vaihda_asiakas"):
                w.vaihda_asiakas(asiakas)
