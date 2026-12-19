"""Pääikkuna: vasen valikko + näkymäpino, yläpalkissa yhteystila, päivitä ja asetukset."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from . import teemat
from .asettelu import Paikka, oletus
from .asetukset import Asetukset
from .ikonit import ikoni
from .kieli import _
from .muotoilu import helsinki
from .nakymat.asetukset_dialogi import AsetusDialogi
from .nakymat.etusivu import Etusivu, EtusivuSivu
from .nakymat.yleiset import Valilehdet
from .oikeudet import Oikeudet, oikeudet_vastauksesta
from .paivitin import Paivitin, Taustahaku


class PaaIkkuna(QMainWindow):
    def __init__(self, asetukset: Asetukset, avain: str, luo_asiakas: Callable, tallenna: Callable,
                 asettelu: list[Paikka] | None = None, tallenna_asettelu: Callable[[list[Paikka]], None] | None = None):
        super().__init__()
        self.setWindowTitle(_("Savun hallintapaneeli"))
        self.resize(1280, 820)
        self.asetukset = asetukset
        self.avain = avain
        self._luo_asiakas = luo_asiakas
        self._tallenna = tallenna
        self.asiakas = luo_asiakas(asetukset.palvelin, avain)
        self.paivitin = Paivitin(self.asiakas, self)
        self.asetusdialogi: AsetusDialogi | None = None
        self._nakymat: dict[str, QWidget] = {}
        self._ikonit: dict[str, str] = {}
        self._osat: dict[str, list[str]] = {}   # valikon tunnus → luettelon ominaisuustunnukset (välilehdet)
        self.oikeudet = Oikeudet()
        self._oikeushaku = Taustahaku(self.asiakas, self)

        tausta = QWidget()
        tausta.setObjectName("Tausta")
        self.setCentralWidget(tausta)
        juuri = QHBoxLayout(tausta)
        juuri.setContentsMargins(0, 0, 0, 0)
        juuri.setSpacing(0)

        self.valikko = QListWidget()
        self.valikko.setObjectName("Valikko")
        self.valikko.setFixedWidth(220)
        self.valikko.setIconSize(QSize(18, 18))
        self.valikko.currentRowChanged.connect(self._valikko_vaihtui)
        juuri.addWidget(self.valikko)

        oikea = QVBoxLayout()
        oikea.setContentsMargins(0, 0, 0, 0)
        oikea.setSpacing(0)
        juuri.addLayout(oikea, 1)

        palkki = QWidget()
        palkki.setObjectName("Ylapalkki")
        palkki.setAttribute(Qt.WA_StyledBackground, True)
        pl = QHBoxLayout(palkki)
        pl.setContentsMargins(18, 10, 18, 10)
        self.otsikko = QLabel(_("Savun hallintapaneeli"))
        self.otsikko.setObjectName("Otsikko")
        self.tila = QLabel(_("Yhdistetään…"))
        self.tila.setObjectName("Toissijainen")
        self.muokkaa_nappi = QPushButton(_("Muokkaa etusivua"))
        self.muokkaa_nappi.setIcon(ikoni("pencil", teemat.nykyinen().teksti, 16))
        self.muokkaa_nappi.clicked.connect(lambda: self.etusivu.aseta_muokkaustila(not self.etusivu.muokkaustila))
        self.paivita_nappi = QPushButton(_("Päivitä"))
        self.paivita_nappi.clicked.connect(self.paivita_nykyinen)
        self.asetukset_nappi = QPushButton(_("Asetukset"))
        self.asetukset_nappi.clicked.connect(self.avaa_asetukset)
        pl.addWidget(self.otsikko)
        pl.addStretch(1)
        pl.addWidget(self.tila)
        pl.addWidget(self.muokkaa_nappi)
        pl.addWidget(self.paivita_nappi)
        pl.addWidget(self.asetukset_nappi)
        oikea.addWidget(palkki)

        self.pino = QStackedWidget()
        oikea.addWidget(self.pino, 1)

        self.etusivu = Etusivu(self.paivitin, lambda: self.asetukset, asettelu if asettelu is not None else oletus(),
                               tallenna_asettelu, sallittu=lambda t: self.oikeudet.sallittu(t, self.asetukset.guild))
        self.etusivu.muokkaus_vaihtui.connect(lambda paalla: self.muokkaa_nappi.setText(_("Valmis") if paalla else _("Muokkaa etusivua")))
        self.lisaa_nakyma("etusivu", _("Etusivu"), "layout-dashboard", EtusivuSivu(self.etusivu))

        self.paivitin.yhteys_muuttui.connect(self._yhteys)
        self.paivitin.virhe.connect(self._virhe)
        teemat.muutos.teema_vaihtui.connect(self._varita_valikko)

        if avain:
            QTimer.singleShot(0, self.paivitin.kaynnista)
            QTimer.singleShot(0, self, self.hae_oikeudet)
        else:
            self.tila.setText(_("API-avain puuttuu"))
            QTimer.singleShot(0, self.avaa_asetukset)

    # --- näkymät ---
    def lisaa_nakyma(self, tunnus: str, otsikko: str, ikoni_nimi: str, widget: QWidget, osat: list[str] | None = None) -> None:
        self._nakymat[tunnus] = widget
        self._osat[tunnus] = osat if osat is not None else [tunnus]
        self._ikonit[tunnus] = ikoni_nimi
        self.pino.addWidget(widget)
        item = QListWidgetItem(ikoni(ikoni_nimi, teemat.nykyinen().korostus, 18), otsikko)
        item.setData(Qt.UserRole, tunnus)
        self.valikko.addItem(item)
        if self.valikko.count() == 1:
            self.valikko.setCurrentRow(0)

    def nayta(self, tunnus: str) -> None:
        for i in range(self.valikko.count()):
            if self.valikko.item(i).data(Qt.UserRole) == tunnus:
                self.valikko.setCurrentRow(i)
                return

    def _valikko_vaihtui(self, rivi: int) -> None:
        if rivi < 0:
            return
        tunnus = self.valikko.item(rivi).data(Qt.UserRole)
        w = self._nakymat[tunnus]
        self.pino.setCurrentWidget(w)
        self.otsikko.setText(_("Savun hallintapaneeli") if tunnus == "etusivu" else self.valikko.item(rivi).text())
        self.muokkaa_nappi.setVisible(tunnus == "etusivu")
        if tunnus != "etusivu" and self.etusivu.muokkaustila:
            self.etusivu.aseta_muokkaustila(False)
        if hasattr(w, "avattu"):
            w.avattu()

    def _varita_valikko(self, *_) -> None:
        t = teemat.nykyinen()
        self.muokkaa_nappi.setIcon(ikoni("pencil", t.teksti, 16))
        for i in range(self.valikko.count()):
            it = self.valikko.item(i)
            it.setIcon(ikoni(self._ikonit[it.data(Qt.UserRole)], t.korostus, 18))

    def paivita_nykyinen(self) -> None:
        w = self.pino.currentWidget()
        if hasattr(w, "paivita"):
            w.paivita()
        else:
            self.paivitin.paivita_nyt()

    # --- oikeudet (henkilökohtaiset avaimet) ---
    def hae_oikeudet(self) -> None:
        self._oikeushaku.asiakas = self.asiakas
        self._oikeushaku.hae("mina", {}, lambda d: self.aseta_oikeudet(oikeudet_vastauksesta(d)), self._oikeusvirhe)

    def _oikeusvirhe(self, viesti: str) -> None:
        if "Tuntematon reitti" in str(viesti):  # vanha palvelin ilman mina-reittiä → kaikki kuten ennen
            self.aseta_oikeudet(Oikeudet())

    def aseta_oikeudet(self, oikeudet: Oikeudet) -> None:
        self.oikeudet = oikeudet
        guild = oikeudet.oma_guild(self.asetukset.guild)
        if guild != self.asetukset.guild:
            self.asetukset.guild = guild
            self._tallenna(self.asetukset, self.avain)
        self._paivita_nakyvyys()

    def _paivita_nakyvyys(self) -> None:
        sallittu = lambda t: self.oikeudet.sallittu(f"nakyma:{t}", self.asetukset.guild)  # noqa: E731
        for i in range(self.valikko.count()):
            it = self.valikko.item(i)
            tunnus = it.data(Qt.UserRole)
            if tunnus == "etusivu":
                continue
            nakyvat = [sallittu(t) for t in self._osat.get(tunnus, [tunnus])]
            it.setHidden(not any(nakyvat))
            w = self._nakymat[tunnus]
            if isinstance(w, Valilehdet) and len(nakyvat) == w.count():
                for j, n in enumerate(nakyvat):
                    w.setTabVisible(j, n)
                if any(nakyvat) and not nakyvat[w.currentIndex()]:
                    w.setCurrentIndex(nakyvat.index(True))
        nykyinen = self.valikko.currentItem()
        if nykyinen is not None and nykyinen.isHidden():
            self.nayta("etusivu")
        self.etusivu.suodatin_muuttui()

    # --- tila ---
    def _yhteys(self, ok: bool, viimeksi) -> None:
        if ok:
            self.tila.setText(_("Yhdistetty"))
        else:
            if viimeksi:
                self.tila.setText(_("Ei yhteyttä savuun (viimeksi {aika})").format(aika=helsinki(viimeksi).strftime("%H:%M")))
            else:
                self.tila.setText(_("Ei yhteyttä savuun"))

    def _virhe(self, avain: str, viesti: str, tyyppi: str) -> None:
        if tyyppi == "avain":
            self.tila.setText(_("API-avain puuttuu tai on väärä — tarkista asetukset"))

    # --- asetukset ja teema ---
    def vaihda_teema(self, nimi: str) -> None:
        self.asetukset.teema = nimi
        teemat.kayta_teema(QApplication.instance(), nimi)

    def avaa_asetukset(self) -> None:
        self.asetusdialogi = AsetusDialogi(self.asetukset, self.avain, self.asiakas if self.avain else None, self)
        self.asetusdialogi.accepted.connect(self._asetukset_tallennettu)
        self.asetusdialogi.open()

    def _asetukset_tallennettu(self) -> None:
        uudet, avain = self.asetusdialogi.tulos()
        vaihtui_yhteys = uudet.palvelin != self.asetukset.palvelin or avain != self.avain
        vaihtui_guild = uudet.guild != self.asetukset.guild
        self.asetukset, self.avain = uudet, avain
        self._tallenna(uudet, avain)
        self.vaihda_teema(uudet.teema)
        if vaihtui_yhteys:
            self.asiakas = self._luo_asiakas(uudet.palvelin, avain)
            self.paivitin.vaihda_asiakas(self.asiakas)
            for w in self._nakymat.values():
                if hasattr(w, "vaihda_asiakas"):
                    w.vaihda_asiakas(self.asiakas)
        if vaihtui_guild:
            self._paivita_nakyvyys()
        if avain:
            self.paivitin.kaynnista()
            if vaihtui_yhteys:
                self.hae_oikeudet()

    def closeEvent(self, e) -> None:
        self.hide()  # ikkuna katoaa heti, vaikka keskeneräinen haku vielä odottaisi
        self.paivitin.pysayta()
        super().closeEvent(e)
