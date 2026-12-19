"""Lämpöseuranta: savulla kerätty historia (kämppä, ulko, Savun CPU), graafi ja CSV-lataus."""
from __future__ import annotations

import time
from datetime import datetime

import pyqtgraph as pg
from PySide6.QtCore import QDateTime, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDateTimeEdit, QFileDialog, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from .. import teemat
from ..kieli import N_, _
from ..muotoilu import helsinki, luku
from ..paivitin import Taustahaku

VALIT = {"24h": ("24 h", 86400), "7vrk": (N_("7 vrk"), 7 * 86400), "30vrk": (N_("30 vrk"), 30 * 86400), "oma": (N_("Oma aikaväli"), None)}
PAIVITYS_MS = 60_000


def aikavali(valinta: str, nyt: float) -> tuple[int, int]:
    return int(nyt - VALIT[valinta][1]), int(nyt)


def sarjan_nimi(sarja: str) -> str:
    if sarja == "koti":
        return _("Kämppä")
    if sarja == "savu_cpu":
        return "Savu CPU"
    if sarja.startswith("ulko_"):
        return _("Ulko: ") + sarja[5:].replace("_", " ").title()
    return sarja


def oletusnimi(sarja: str, alku: float, loppu: float) -> str:
    pv = lambda ts: datetime.fromtimestamp(ts, helsinki(0).tzinfo).strftime("%Y-%m-%d")
    return f"{sarja}_{pv(alku)}_{pv(loppu)}.csv"


def tallenna_csv(asiakas, sarja: str, alku: int, loppu: int, polku: str) -> None:
    data = asiakas.lataa("historia", sarja=sarja, alku=alku, loppu=loppu, muoto="csv")
    with open(polku, "wb") as f:
        f.write(data)


class LampoNakyma(QWidget):
    def __init__(self, asiakas, parent=None):
        super().__init__(parent)
        self.haku = Taustahaku(asiakas, self)
        self.valinnat: dict[str, QCheckBox] = {}
        self._pyynto = 0  # vain uusimman haun vastaukset piirretään
        self._viive = QTimer(self)  # oman aikavälin näppäily/rullaus → yksi haku 0,5 s päästä
        self._viive.setSingleShot(True)
        self._viive.setInterval(500)
        self._viive.timeout.connect(self.paivita)
        self.kayrat: dict[str, pg.PlotDataItem] = {}
        self._viimeisimmat: dict[str, dict] = {}

        v = QVBoxLayout(self)
        v.setContentsMargins(18, 18, 18, 18)
        ohjaimet = QHBoxLayout()
        self.sarjarivi = QHBoxLayout()
        ohjaimet.addLayout(self.sarjarivi)
        ohjaimet.addStretch(1)
        self.vali = QComboBox()
        for avain, (teksti, _sek) in VALIT.items():
            self.vali.addItem(_(teksti), avain)
        self.vali.setCurrentIndex(1)
        self.vali.currentIndexChanged.connect(self._vali_vaihtui)
        self.alku = QDateTimeEdit(QDateTime.currentDateTime().addDays(-7))
        self.loppu = QDateTimeEdit(QDateTime.currentDateTime())
        for w in (self.alku, self.loppu):
            w.setDisplayFormat("d.M.yyyy HH:mm")
            w.setCalendarPopup(True)
            w.hide()
            w.dateTimeChanged.connect(lambda *_: self._viive.start())
        lataa = QPushButton(_("Lataa CSV"))
        lataa.clicked.connect(self.lataa_csv)
        for w in (self.vali, self.alku, self.loppu, lataa):
            ohjaimet.addWidget(w)
        v.addLayout(ohjaimet)

        self.nykyarvot = QLabel("")
        self.nykyarvot.setObjectName("Iso")
        v.addWidget(self.nykyarvot)
        self.graafi = pg.PlotWidget(axisItems={"bottom": pg.DateAxisItem()})
        self.graafi.setBackground(None)
        self.graafi.setStyleSheet("background: transparent; border: none;")
        self.graafi.showGrid(x=True, y=True, alpha=0.15)
        self.graafi.setLabel("left", "°C")
        self.legenda = self.graafi.addLegend(offset=(10, 10))
        v.addWidget(self.graafi, 1)
        self.viesti = QLabel("")
        self.viesti.setObjectName("Toissijainen")
        v.addWidget(self.viesti)

        self.ajastin = QTimer(self)
        self.ajastin.timeout.connect(self.paivita)
        teemat.muutos.teema_vaihtui.connect(self._teema)

    # --- elinkaari ---
    def avattu(self) -> None:
        self.haku.hae("historia/sarjat", {}, self._sarjat, self._virhe)
        self.ajastin.start(PAIVITYS_MS)

    def hideEvent(self, e) -> None:
        self.ajastin.stop()
        super().hideEvent(e)

    def vaihda_asiakas(self, asiakas) -> None:
        self.haku.asiakas = asiakas

    def _sarjat(self, data) -> None:
        sarjat = sorted(data.get("sarjat", []), key=lambda s: (s != "koti", not s.startswith("ulko_"), s))
        for s in sarjat:
            if s in self.valinnat:
                continue
            cb = QCheckBox(sarjan_nimi(s))
            cb.setChecked(s == "koti")
            cb.toggled.connect(lambda *_: self.paivita())
            self.valinnat[s] = cb
            self.sarjarivi.addWidget(cb)
        self.paivita()

    def _vali_vaihtui(self) -> None:
        oma = self.vali.currentData() == "oma"
        self.alku.setVisible(oma)
        self.loppu.setVisible(oma)
        self.paivita()

    def nykyinen_vali(self) -> tuple[int, int]:
        if self.vali.currentData() == "oma":
            return self.alku.dateTime().toSecsSinceEpoch(), self.loppu.dateTime().toSecsSinceEpoch()
        return aikavali(self.vali.currentData(), time.time())

    def valitut(self) -> list[str]:
        return [s for s, cb in self.valinnat.items() if cb.isChecked()]

    # --- data ---
    def paivita(self) -> None:
        self._pyynto += 1
        pyynto = self._pyynto
        alku, loppu = self.nykyinen_vali()
        for s in list(self.kayrat):
            if s not in self.valitut():
                self.graafi.removeItem(self.kayrat.pop(s))
                self._viimeisimmat.pop(s, None)
        if not self.valitut():
            self.viesti.setText(_("Valitse vähintään yksi sarja"))
            self._nayta_nykyarvot()
            return
        for s in self.valitut():
            self.haku.hae("historia", {"sarja": s, "alku": alku, "loppu": loppu},
                          lambda d, s=s: self._piirra(s, d, pyynto), self._virhe)

    def _piirra(self, sarja: str, data, pyynto: int | None = None) -> None:
        if sarja not in self.valitut() or (pyynto is not None and pyynto != self._pyynto):
            return
        pisteet = data.get("pisteet", [])
        if sarja not in self.kayrat:
            self.kayrat[sarja] = self.graafi.plot([], [], name=sarjan_nimi(sarja))
            self._teema(teemat.nykyinen())
        self.kayrat[sarja].setData([p["ts"] for p in pisteet], [p["arvo"] for p in pisteet])
        if pisteet:
            self._viimeisimmat[sarja] = pisteet[-1]
        else:
            self._viimeisimmat.pop(sarja, None)
        tyhjat = [sarjan_nimi(s) for s in self.valitut() if s in self.kayrat and s not in self._viimeisimmat]
        if len(tyhjat) == len(self.valitut()):
            self.viesti.setText(_("Ei mittauksia valitulla aikavälillä"))
        elif tyhjat:
            self.viesti.setText(_("Ei mittauksia valitulla aikavälillä: {sarjat}").format(sarjat=", ".join(tyhjat)))
        else:
            self.viesti.setText(_("Päivitetty {aika}").format(aika=helsinki(time.time()).strftime('%H:%M')))
        self._nayta_nykyarvot()

    def _nayta_nykyarvot(self) -> None:
        osat = [f"{sarjan_nimi(s)} {luku(p['arvo'], 1)} °C" for s, p in self._viimeisimmat.items()]
        self.nykyarvot.setText("   ".join(osat))

    def _virhe(self, viesti: str) -> None:
        self.viesti.setText(viesti)

    def _teema(self, t) -> None:
        varit = [t.korostus, t.varjo or "#ff4fa3", t.nousu, t.lasku, t.toissijainen]
        for i, s in enumerate(self.kayrat):
            self.kayrat[s].setPen(pg.mkPen(varit[i % len(varit)], width=2))
        for akseli in ("left", "bottom"):
            self.graafi.getAxis(akseli).setTextPen(t.teksti)
            self.graafi.getAxis(akseli).setPen(t.toissijainen)

    # --- CSV ---
    def lataa_csv(self) -> None:
        alku, loppu = self.nykyinen_vali()
        valitut = self.valitut()
        if not valitut:
            self.viesti.setText(_("Valitse ladattava sarja"))
            return
        if len(valitut) == 1:
            polku, _suodatin = QFileDialog.getSaveFileName(self, _("Tallenna CSV"), oletusnimi(valitut[0], alku, loppu), "CSV (*.csv)")
            kohteet = [(valitut[0], polku)] if polku else []
        else:
            kansio = QFileDialog.getExistingDirectory(self, _("Valitse kansio CSV-tiedostoille"))
            kohteet = [(s, f"{kansio}/{oletusnimi(s, alku, loppu)}") for s in valitut] if kansio else []
        for sarja, polku in kohteet:
            self.haku.hae("historia", {"sarja": sarja, "alku": alku, "loppu": loppu, "muoto": "csv"},
                          lambda data, p=polku: self._kirjoita(p, data), self._virhe, lataa=True)

    def _kirjoita(self, polku: str, data: bytes) -> None:
        try:
            with open(polku, "wb") as f:
                f.write(data)
            self.viesti.setText(_("Tallennettu {polku}").format(polku=polku))
        except OSError as e:
            self.viesti.setText(_("Tallennus epäonnistui: {virhe}").format(virhe=e))
