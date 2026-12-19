"""Päivän nimipäivät."""
from __future__ import annotations

from ..kieli import _
from .pohja import Ruutu, label


class NimipaivaRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("Nimipäivät tänään"), "calendar-heart", parent)

    def piirra(self, data) -> None:
        nimet = data or []
        if not nimet:
            self.sisalto.addWidget(label(_("Ei nimipäiviä tänään"), "Toissijainen"))
            return
        self.sisalto.addWidget(label(", ".join(nimet), sana=True))
