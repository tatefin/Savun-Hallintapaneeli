"""Unipisteet (botin /uni-kaava savulla)."""
from __future__ import annotations

from PySide6.QtWidgets import QDoubleSpinBox, QFormLayout, QLabel, QPushButton, QSpinBox

from ..kieli import N_, _
from .yleiset import Perusnakyma

OSAT = {"kesto": N_("Kesto"), "syva": N_("Syvä uni"), "kevyt": N_("Kevyt uni"), "rem": N_("REM-uni"), "heraamiset": N_("Heräämiset")}


def luokka(p: int) -> str:
    return _("Erinomainen") if p >= 85 else _("Hyvä") if p >= 70 else _("Kohtalainen") if p >= 55 else _("Heikko")


class UniNakyma(Perusnakyma):
    def __init__(self, asiakas, parent=None):
        super().__init__(asiakas, parent)
        f = QFormLayout()
        self.tunnit = QDoubleSpinBox(); self.tunnit.setRange(0, 16); self.tunnit.setDecimals(1); self.tunnit.setValue(7.5); self.tunnit.setSuffix(" h")
        self.syva, self.kevyt, self.rem = (QDoubleSpinBox() for _i in range(3))
        for w, v in ((self.syva, 20), (self.kevyt, 55), (self.rem, 20)):
            w.setRange(0, 100); w.setDecimals(0); w.setValue(v); w.setSuffix(" %")
        self.heraamiset = QSpinBox(); self.heraamiset.setRange(0, 30); self.heraamiset.setValue(2)
        f.addRow(_("Aika vuoteessa"), self.tunnit)
        f.addRow(_("Syvä uni"), self.syva)
        f.addRow(_("Kevyt uni"), self.kevyt)
        f.addRow(_("REM-uni"), self.rem)
        f.addRow(_("Heräämiskerrat"), self.heraamiset)
        self.ulko.addLayout(f)
        b = QPushButton(_("Laske unipisteet"))
        b.clicked.connect(self.laske)
        self.ulko.addWidget(b)
        self.tulos = QLabel("")
        self.tulos.setObjectName("Iso")
        self.osat = QLabel("")
        self.ulko.addWidget(self.tulos)
        self.ulko.addWidget(self.osat)
        self.ulko.addStretch(1)
        self.ulko.addWidget(self.viesti)
        self._haettu = True  # ei automaattihakua
        self.automaatti.timeout.disconnect()

    def laske(self) -> None:
        self.hae("uni", {"tunnit": self.tunnit.value(), "syva": self.syva.value(), "kevyt": self.kevyt.value(),
                         "rem": self.rem.value(), "heraamiset": self.heraamiset.value()}, self._nayta)

    def paivita(self) -> None:
        self.laske()

    def _nayta(self, d) -> None:
        self.tulos.setText(f"{d['kokonais']} / 100 · {luokka(d['kokonais'])}")
        self.osat.setText("   ".join(f"{_(OSAT[k]) if k in OSAT else k} {v}" for k, v in d.get("osat", {}).items()))
