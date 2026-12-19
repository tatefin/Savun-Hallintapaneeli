"""Asetukset: palvelin, API-avain, paikkakunta, pysäkki, osakkeet, Discord-palvelin, teema."""
from __future__ import annotations

from dataclasses import replace

from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QVBoxLayout)

from .. import teemat
from ..asetukset import Asetukset
from ..kieli import KIELET, _
from ..paivitin import Taustahaku

OMA_AVAIN_URL = "https://savu.dy.fi/botti-admin/oma-avain"


class AsetusDialogi(QDialog):
    def __init__(self, asetukset: Asetukset, avain: str, asiakas=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Asetukset · Savun hallintapaneeli"))
        self.setMinimumWidth(480)
        self.asiakas = asiakas
        self.taustahaku = Taustahaku(asiakas, self) if asiakas is not None else None
        self._alku = asetukset

        self.palvelin = QLineEdit(asetukset.palvelin)
        self.avain = QLineEdit(avain)
        self.avain.setEchoMode(QLineEdit.Password)
        self.avain.setPlaceholderText(_("savu_… (oma avain paneelista tai /avain luo)"))
        self.avainlinkki = QLabel(_('<a href="{url}">Hae oma API-avain</a> · tai Discordissa <code>/avain luo</code>').format(url=OMA_AVAIN_URL))
        self.avainlinkki.setOpenExternalLinks(True)
        self.avainlinkki.setObjectName("Toissijainen")
        self.paikkakunta = QLineEdit(asetukset.paikkakunta)
        self.pysakki = QLineEdit(asetukset.pysakki)
        self.linja = QLineEdit(asetukset.linja)
        self.linja.setPlaceholderText(_("kaikki linjat"))
        self.osakkeet = QLineEdit(", ".join(asetukset.osakkeet))
        self.osakkeet.setPlaceholderText(_("esim. BTC-USD, ETH-USD, NOKIA.HE"))
        self.osakehaku = QLineEdit()
        self.osakehaku.setPlaceholderText(_("Hae yhtiö nimellä, esim. Nokia"))
        hae = QPushButton(_("Lisää"))
        hae.clicked.connect(self._hae_osake)
        haku_rivi = QHBoxLayout()
        haku_rivi.addWidget(self.osakehaku, 1)
        haku_rivi.addWidget(hae)
        self.hakutulos = QLabel("")
        self.hakutulos.setObjectName("Toissijainen")

        self.guild = QComboBox()
        self.guild.setEditable(True)
        self.guild.addItem(_("(ei valittu)"), "")
        if asetukset.guild:
            self.guild.addItem(asetukset.guild, asetukset.guild)
            self.guild.setCurrentIndex(1)
        lataa = QPushButton(_("Hae palvelimet"))
        lataa.clicked.connect(self._hae_guildit)
        guild_rivi = QHBoxLayout()
        guild_rivi.addWidget(self.guild, 1)
        guild_rivi.addWidget(lataa)

        self.teema = QComboBox()
        for nimi, t in teemat.TEEMAT.items():
            self.teema.addItem(_(t.nayttonimi), nimi)
        self.teema.setCurrentIndex(max(0, self.teema.findData(asetukset.teema)))

        self.kieli = QComboBox()
        self.kieli.addItem(_("Järjestelmän kieli"), "")
        for koodi, nimi in KIELET.items():
            self.kieli.addItem(nimi, koodi)
        self.kieli.setCurrentIndex(max(0, self.kieli.findData(asetukset.kieli)))
        self.kieliohje = QLabel(_("Kieli vaihtuu, kun käynnistät sovelluksen uudelleen."))
        self.kieliohje.setObjectName("Toissijainen")
        self.webkamera = QLineEdit(asetukset.webkamera)
        self.webkamera.setPlaceholderText(_("esim. http://webkamera.lan/ (tyhjä = ei linkkiä)"))

        f = QFormLayout()
        f.addRow(_("Palvelimen osoite"), self.palvelin)
        f.addRow(_("API-avain"), self.avain)
        f.addRow("", self.avainlinkki)
        f.addRow(_("Sään paikkakunta"), self.paikkakunta)
        f.addRow(_("HSL-pysäkki"), self.pysakki)
        f.addRow(_("Linja"), self.linja)
        f.addRow(_("Kurssit"), self.osakkeet)
        f.addRow("", haku_rivi)
        f.addRow("", self.hakutulos)
        f.addRow(_("Discord-palvelin"), guild_rivi)
        f.addRow(_("Teema"), self.teema)
        f.addRow(_("Kieli"), self.kieli)
        f.addRow("", self.kieliohje)
        f.addRow(_("Webkamera"), self.webkamera)

        napit = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        napit.button(QDialogButtonBox.Save).setText(_("Tallenna"))
        napit.button(QDialogButtonBox.Cancel).setText(_("Peruuta"))
        napit.accepted.connect(self.accept)
        napit.rejected.connect(self.reject)
        v = QVBoxLayout(self)
        v.addLayout(f)
        v.addWidget(napit)

    def _hae_osake(self) -> None:
        haku = self.osakehaku.text().strip()
        if not haku or self.taustahaku is None:
            return
        self.hakutulos.setText(_("Haetaan…"))
        self.taustahaku.hae("kurssi/haku", {"q": haku}, lambda d: self._lisaa_osake(d["ticker"]),
                            lambda v: self.hakutulos.setText(_("Ei löytynyt: {virhe}").format(virhe=v)))

    def _lisaa_osake(self, ticker: str) -> None:
        nykyiset = self._osakelista()
        if ticker not in nykyiset:
            self.osakkeet.setText(", ".join(nykyiset + [ticker]))
        self.hakutulos.setText(_("Lisätty {ticker}").format(ticker=ticker))
        self.osakehaku.clear()

    def _hae_guildit(self) -> None:
        if self.taustahaku is None:
            return
        self.hakutulos.setText(_("Haetaan palvelimia…"))
        self.taustahaku.hae("guildit", {}, self._nayta_guildit,
                            lambda v: self.hakutulos.setText(_("Palvelimien haku epäonnistui: {virhe}").format(virhe=v)))

    def _nayta_guildit(self, guildit: list) -> None:
        self.hakutulos.setText("")
        valittu = self.guild.currentData() or self._alku.guild
        self.guild.clear()
        self.guild.addItem(_("(ei valittu)"), "")
        for g in guildit:
            self.guild.addItem(g["nimi"], g["id"])
        self.guild.setCurrentIndex(max(0, self.guild.findData(valittu)))

    def _osakelista(self) -> list[str]:
        return [s.strip().upper() for s in self.osakkeet.text().replace(";", ",").split(",") if s.strip()]

    def tulos(self) -> tuple[Asetukset, str]:
        guild = self.guild.currentData()
        if guild is None:  # käsin kirjoitettu ID
            guild = self.guild.currentText().strip()
        return replace(
            self._alku,
            palvelin=self.palvelin.text().strip().rstrip("/") or self._alku.palvelin,
            paikkakunta=self.paikkakunta.text().strip() or self._alku.paikkakunta,
            pysakki=self.pysakki.text().strip(),
            linja=self.linja.text().strip(),
            osakkeet=self._osakelista(),
            guild=guild or "",
            teema=self.teema.currentData(),
            kieli=self.kieli.currentData(),
            webkamera=self.webkamera.text().strip(),
        ), self.avain.text().strip()
