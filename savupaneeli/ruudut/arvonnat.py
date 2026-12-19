"""Etusivun Lotto- ja Eurojackpot-ruutu: viimeisimmät oikeat numerot."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel

from .. import teemat
from ..kieli import _
from .pohja import Ruutu, label

EJ_TAHTI = "#f5b800"


def pallo(n: str, vari: str, teksti: str = "#ffffff", koko: int = 34) -> QLabel:
    l = QLabel(str(n))
    l.setAlignment(Qt.AlignCenter)
    l.setFixedSize(koko, koko)
    l.setStyleSheet(f"background:{vari}; color:{teksti}; border-radius:{koko // 2}px; font-weight:700; font-size:12pt;")
    return l


class ArvontaRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("Lotto ja Eurojackpot"), "ticket", parent)

    def _peli(self, nimi: str, d: dict | None, lisat: list[tuple[list, str, str]]) -> None:
        if not d or d.get("virhe"):
            self.sisalto.addWidget(label(f"<b>{nimi}</b> · {(d or {}).get('virhe') or _('ei tietoa')}", "Toissijainen"))
            return
        self.sisalto.addWidget(label(f"<b>{nimi}</b> · {d.get('paiva', '')}"))
        rivi = QHBoxLayout()
        rivi.setSpacing(5)
        for n in d.get("numerot", []):
            rivi.addWidget(pallo(n, teemat.nykyinen().korostus))
        for numerot, vari, teksti in lisat:
            for n in numerot:
                rivi.addWidget(pallo(n, vari, teksti))
        rivi.addStretch(1)
        self.sisalto.addLayout(rivi)

    def piirra(self, d) -> None:
        t = teemat.nykyinen()
        lotto, ej = d.get("lotto"), d.get("eurojackpot")
        self._peli("Lotto", lotto, [((lotto or {}).get("lisanumerot", []), t.toissijainen, "#ffffff")])
        if lotto and lotto.get("plus"):
            self.sisalto.addWidget(label(_("Plus-numero {n}").format(n=lotto["plus"]), "Toissijainen"))
        self._peli("Eurojackpot", ej, [((ej or {}).get("tahdet", []), EJ_TAHTI, "#2a1a00")])
        if ej and ej.get("potti"):
            self.sisalto.addWidget(label(_("Seuraava potti {potti}").format(potti=ej["potti"]) + (f" · {ej['seuraava']}" if ej.get("seuraava") else ""),
                                         "Toissijainen", sana=True))
