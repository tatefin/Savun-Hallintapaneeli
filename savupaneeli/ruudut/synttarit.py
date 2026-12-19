"""Päivän ja lähestyvät synttärit (seuraavat 30 pv)."""
from __future__ import annotations

from html import escape

from ..kieli import _
from .pohja import Ruutu, label


def kuvaus(s: dict) -> str:
    if s["paivia"] == 0:
        return _("Tänään")
    if s["paivia"] == 1:
        return _("Huomenna")
    kk, pv = s["paiva"].split("-")
    return _("{pv}.{kk}. ({n} pv)").format(pv=int(pv), kk=int(kk), n=s["paivia"])


class SynttariRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("Synttärit"), "cake", parent)

    def piirra(self, data) -> None:
        if not data:
            self.sisalto.addWidget(label(_("Ei synttäreitä lähiaikoina"), "Toissijainen"))
            return
        for s in data[:6]:
            l = label(f"<b>{kuvaus(s)}</b> · {escape(', '.join(s['nimet']))}", sana=True)
            if s["paivia"] == 0:
                l.setObjectName("Nousu")
            self.sisalto.addWidget(l)
