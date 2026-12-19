"""Etusivun kolme uusinta uutista (Ampparit), otsikot linkkeinä."""
from __future__ import annotations

from html import escape

from PySide6.QtCore import Qt

from .. import teemat
from ..kieli import _
from .pohja import Ruutu, label

MAARA = 3


class UutisRuutu(Ruutu):
    def __init__(self, parent=None):
        super().__init__(_("Uusimmat uutiset"), "newspaper", parent)

    def piirra(self, data) -> None:
        uutiset = (data or [])[:MAARA]
        if not uutiset:
            self.sisalto.addWidget(label(_("Ei uutisia"), "Toissijainen"))
            return
        vari = teemat.nykyinen().teksti
        for u in uutiset:
            l = label(f'<a href="{escape(u.get("linkki", ""), quote=True)}" style="color:{vari}; text-decoration:none;">'
                      f'{escape(u.get("otsikko", ""))}</a>', sana=True)
            l.setTextInteractionFlags(Qt.TextBrowserInteraction)
            l.setOpenExternalLinks(True)
            l.setToolTip(u.get("linkki", ""))
            self.sisalto.addWidget(l)
        self.sisalto.addWidget(label(_("Lähde: Ampparit"), "Toissijainen"))
