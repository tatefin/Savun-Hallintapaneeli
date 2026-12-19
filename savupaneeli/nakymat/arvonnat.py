"""Lotto ja Eurojackpot: viimeisimmät numerot ja voitonjako."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QWidget, QHeaderView

from .. import teemat
from ..kieli import _
from ..ruudut.pohja import Ruutu, label
from .yleiset import Perusnakyma


def pallo(n: str, vari: str, teksti: str = "#ffffff") -> QLabel:
    l = QLabel(str(n))
    l.setAlignment(Qt.AlignCenter)
    l.setFixedSize(38, 38)
    sade = 19
    l.setStyleSheet(f"background:{vari}; color:{teksti}; border-radius:{sade}px; font-weight:700; font-size:13pt;")
    return l


def voitot_taulu(rivit: list[dict]) -> QTableWidget:
    t = QTableWidget(len(rivit), 3)
    t.setHorizontalHeaderLabels([_("Luokka"), _("Voittajia"), _("Voitto")])
    t.verticalHeader().hide()
    t.setEditTriggers(QTableWidget.NoEditTriggers)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    for i, r in enumerate(rivit):
        for s, k in enumerate(("luokka", "voittajia", "voitto")):
            t.setItem(i, s, QTableWidgetItem(str(r.get(k, ""))))
    t.setMinimumHeight(min(420, 34 + 30 * len(rivit)))
    return t


class _ArvontaRuutu(Ruutu):
    def piirra(self, d) -> None:
        t = teemat.nykyinen()
        self.sisalto.addWidget(label(_("Arvonta {paiva}").format(paiva=d.get('paiva', '')), "Toissijainen"))
        rivi = QHBoxLayout()
        for n in d.get("numerot", []):
            rivi.addWidget(pallo(n, t.korostus))
        for n in d.get("lisanumerot", []):
            rivi.addWidget(pallo(n, t.toissijainen))
        for n in d.get("tahdet", []):
            rivi.addWidget(pallo(n, "#f5b800", "#2a1a00"))
        rivi.addStretch(1)
        self.sisalto.addLayout(rivi)
        if d.get("plus"):
            self.sisalto.addWidget(label(_("Plus-numero: {n}").format(n=d['plus'])))
        if d.get("potti"):
            self.sisalto.addWidget(label(_("Seuraava potti {potti}").format(potti=d['potti']) + (_(", arvonta {aika}").format(aika=d['seuraava']) if d.get("seuraava") else "")))
        vj = d.get("voitonjako") or []
        if vj and "rivit" in vj[0]:
            rivit = [{**r, "luokka": f"{osio.get('otsikko', '')}: {r.get('luokka', '')}" if len(vj) > 1 else r.get("luokka", "")}
                     for osio in vj for r in osio.get("rivit", [])]
        else:
            rivit = vj
        if rivit:
            self.sisalto.addWidget(voitot_taulu(rivit))


class ArvontaNakyma(Perusnakyma):
    def __init__(self, asiakas, parent=None):
        super().__init__(asiakas, parent)
        w = QWidget()
        g = QGridLayout(w)
        g.setSpacing(18)
        self.lotto = _ArvontaRuutu("Lotto", "ticket")
        self.ej = _ArvontaRuutu("Eurojackpot", "ticket")
        g.addWidget(self.lotto, 0, 0)
        g.addWidget(self.ej, 0, 1)
        self.ulko.addWidget(w, 1)
        self.ulko.addWidget(self.viesti)

    def paivita(self) -> None:
        self.hae("lotto", {}, self.lotto.aseta_data)
        self.hae("eurojackpot", {}, self.ej.aseta_data)
