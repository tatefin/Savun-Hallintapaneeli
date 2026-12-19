"""Savu-palvelin: CPU-lämpö, käyntiaika, kuorma, PP2-host, TM-palvelin, webkamera ja web-paneeli."""
from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QWidget

from ..kieli import _
from ..muotoilu import luku
from ..ruudut.pohja import Ruutu, label
from .yleiset import Perusnakyma, avaa_linkki

WEB_PANEELI = "https://savu.dy.fi/botti-admin/"


def kesto(s: int) -> str:
    pv, s = divmod(int(s), 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    return " ".join(o for o in (_("{n} pv").format(n=pv) if pv else "", f"{h} h" if h or pv else "", f"{m} min" if not pv else "") if o)


class _Tieto(Ruutu):
    def piirra(self, rivit) -> None:
        for r in rivit:
            self.sisalto.addWidget(label(r[0], r[1] if len(r) > 1 else None, sana=True))


class SavuNakyma(Perusnakyma):
    def __init__(self, asiakas, asetukset=None, parent=None):
        super().__init__(asiakas, parent)
        napit = QHBoxLayout()
        webkamera = asetukset().webkamera if asetukset else ""
        for teksti, url in ((_("Webkamera"), webkamera), (_("Web-hallintapaneeli"), WEB_PANEELI)):
            if not url:
                continue
            b = QPushButton(teksti)
            b.clicked.connect(lambda _=False, u=url: avaa_linkki(u))
            napit.addWidget(b)
        napit.addStretch(1)
        self.ulko.addLayout(napit)
        w = QWidget()
        g = QGridLayout(w)
        g.setSpacing(18)
        self.kone = _Tieto(_("Palvelin"), "cpu")
        self.pp2 = _Tieto(_("Pro Pilkki 2 -host"), "fish")
        self.tm = _Tieto(_("Trackmania-palvelin"), "gamepad-2")
        g.addWidget(self.kone, 0, 0)
        g.addWidget(self.pp2, 0, 1)
        g.addWidget(self.tm, 0, 2)
        for s in range(3):
            g.setColumnStretch(s, 1)
        self.ulko.addWidget(w)
        self.ulko.addStretch(1)
        self.ulko.addWidget(self.viesti)

    def paivita(self) -> None:
        self.hae("savu", {}, self._nayta)

    def _nayta(self, d) -> None:
        k = d.get("kuorma") or [0, 0, 0]
        cpu = d.get("cpu")
        self.kone.aseta_data([(f"{luku(cpu, 1)} °C" if cpu is not None else "–", "Iso"),
                              (_("käynnissä {kesto}").format(kesto=kesto(d.get('uptimeS', 0))),),
                              (_("kuorma {a} / {b} / {c}").format(a=luku(k[0], 2), b=luku(k[1], 2), c=luku(k[2], 2)), "Toissijainen")])
        p = d.get("pp2")
        if p:
            self.pp2.aseta_data([(p.get("nimi", ""), "Linja"), (_("Kartta: {kartta}").format(kartta=p.get('kartta', '')),),
                                 (_("Pelaajat: {n}").format(n=p.get('pelaajat', '')),), (_("Aika: {aika}").format(aika=p.get('aika', '')),),
                                 (_("Käynnissä {aika} · {versio}").format(aika=p.get('uptime', ''), versio=p.get('versio', '')), "Toissijainen")])
        else:
            self.pp2.aseta_data([(_("PP2-host ei listalla"), "Toissijainen")])
        tm = d.get("tm")
        if tm and tm.get("online", True):
            rivit = [(str(tm.get("nimi") or tm.get("name") or "Online"), "Linja")]
            for avain, nimi in (("kartta", _("Kartta")), ("pelaajat", _("Pelaajat"))):
                if tm.get(avain) is not None:
                    rivit.append((f"{nimi}: {tm[avain]}",))
            self.tm.aseta_data(rivit)
        else:
            self.tm.aseta_data([(_("Palvelin ei ole käynnissä"), "Toissijainen")])
