"""Etusivu: käyttäjän itse koottava ruudukko.

Ruutuja on kahta lajia: tiiviit valmisruudut (HSL, sää, kurssit…) jotka Paivitin päivittää ajastetusti, ja
upotetut näkymät (mikä tahansa valikon näkymä tai välilehti omana kopionaan). Muokkaustilassa ruutuja voi
raahata, levittää, korottaa, säätää, poistaa ja lisätä; asettelu tallennetaan jokaisen muutoksen jälkeen.
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QMimeData, QPoint, Qt, Signal
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QMenu, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from .. import teemat
from ..asettelu import KORKEUDET, SARAKKEET, Paikka, oletus, pakkaa, siirra, uusi_id
from ..asetukset import Asetukset
from ..ikonit import ikoni, pikselikartta
from ..kieli import N_, _
from ..luettelo import VALMIIT, ominaisuus, valikko
from ..paivitin import Paivitin, Taustahaku
from ..ruudut.arvonnat import ArvontaRuutu
from ..ruudut.hsl import HslRuutu
from ..ruudut.kissa import KissaRuutu
from ..ruudut.kotilampo import KotiLampoRuutu
from ..ruudut.kurssit import KurssiRuutu
from ..ruudut.nimipaivat import NimipaivaRuutu
from ..ruudut.pohja import Ruutu, tyhjenna, varita_kuvakkeet
from ..ruudut.saa import SaaRuutu
from ..ruudut.synttarit import SynttariRuutu
from ..ruudut.uutiset import UutisRuutu

AUTOMAATTI_S = 300
MIME = "application/x-savu-ruutu"
VARJOVARA = 6

# tyyppi: (ruutuluokka, polku tai None, päivitysväli s) — koko etusivu päivittyy vähintään 5 min välein.
VALMISRUUDUT: dict[str, tuple[type[Ruutu], str | None, int]] = {
    "hsl": (HslRuutu, "hsl/lahdot", 30), "kurssit": (KurssiRuutu, "kurssit", 60),
    "saa": (SaaRuutu, "saa", AUTOMAATTI_S), "kotilampo": (KotiLampoRuutu, "kotilampo", AUTOMAATTI_S),
    "nimipaivat": (NimipaivaRuutu, "nimipaivat", AUTOMAATTI_S), "synttarit": (SynttariRuutu, "synttarit", AUTOMAATTI_S),
    "arvonnat": (ArvontaRuutu, "arvonnat", AUTOMAATTI_S), "uutiset": (UutisRuutu, "uutiset", AUTOMAATTI_S),
    "kissa": (KissaRuutu, None, 0),
}
VALIT = {t: (polku, vali) for t, (_luokka, polku, vali) in VALMISRUUDUT.items() if polku}

# Ruutukohtaiset asetukset: tyyppi → [(avain, otsikko)]. Tyhjä arvo = yleiset asetukset.
RUUTUASETUKSET: dict[str, list[tuple[str, str]]] = {
    "hsl": [("pysakki", N_("Pysäkki")), ("linja", N_("Linja"))],
    "saa": [("paikkakunta", N_("Paikkakunta"))],
    "kurssit": [("osakkeet", N_("Osakkeet (pilkuilla)"))],
    "synttarit": [("guild", N_("Discord-palvelin"))],
}
KORKEUSNIMET = {"matala": N_("matala"), "normaali": N_("normaali"), "korkea": N_("korkea")}


class NakymaRuutu(Ruutu):
    """Valikon näkymä upotettuna etusivun ruutuun."""

    def __init__(self, otsikko: str, ikoni_nimi: str, nakyma: QWidget, parent=None):
        super().__init__(otsikko, ikoni_nimi, parent)
        tyhjenna(self.sisalto)
        self.nakyma = nakyma
        ulko = getattr(nakyma, "ulko", None) or nakyma.layout()
        if ulko is not None:
            ulko.setContentsMargins(0, 0, 0, 0)
        self.runko.takeAt(self.runko.count() - 1)  # pohjan venyttäjä pois: näkymä täyttää ruudun
        self.runko.setContentsMargins(8, 8, 8, 8)
        self.sisalto.addWidget(nakyma, 1)
        self.runko.setStretch(0, 1)

    def piirra(self, data) -> None:
        pass

    def aseta_korkeus(self, korkeus: str) -> None:
        self.setFixedHeight(KORKEUDET.get(korkeus, KORKEUDET["normaali"]))

    def avattu(self) -> None:
        if hasattr(self.nakyma, "avattu"):
            self.nakyma.avattu()

    def paivita(self) -> None:
        if hasattr(self.nakyma, "paivita"):
            self.nakyma.paivita()

    def vaihda_asiakas(self, asiakas) -> None:
        if hasattr(self.nakyma, "vaihda_asiakas"):
            self.nakyma.vaihda_asiakas(asiakas)


class _Kahva(QLabel):
    """Raahauskahva: vetämällä ruudun voi pudottaa toisen ruudun kohdalle."""

    def __init__(self, kehys: "RuutuKehys"):
        super().__init__()
        self.setObjectName("Kahva")
        self.kehys = kehys
        self.setPixmap(pikselikartta("grip-vertical", teemat.nykyinen().korostus, 18))
        self.setProperty("ikoni", "grip-vertical")
        self.setProperty("ikoni_koko", 18)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip(_("Raahaa siirtääksesi"))
        self._alku: QPoint | None = None

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._alku = e.position().toPoint()

    def mouseMoveEvent(self, e) -> None:
        if self._alku is None or (e.position().toPoint() - self._alku).manhattanLength() < 6:
            return
        self._alku = None
        mime = QMimeData()
        mime.setData(MIME, self.kehys.id.encode())
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(self.kehys.ruutu.grab().scaledToWidth(260, Qt.SmoothTransformation))
        drag.exec(Qt.MoveAction)


class RuutuKehys(QWidget):
    """Ruutu + muokkaustilan työkalurivi (kahva, leveys, korkeus, asetukset, poisto). Ottaa vastaan pudotuksia."""

    def __init__(self, etusivu: "Etusivu", paikka: Paikka, ruutu: Ruutu, nimi: str):
        super().__init__()
        self.setObjectName("RuutuKehys")
        self.etusivu, self.id, self.ruutu = etusivu, paikka.id, ruutu
        self.setAcceptDrops(True)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, VARJOVARA, VARJOVARA)  # ruudun kova varjo piirtyy kehyksen sisään
        v.setSpacing(4)

        self.tyokalut = QWidget()
        self.tyokalut.setObjectName("RuutuTyokalut")
        self.tyokalut.setAttribute(Qt.WA_StyledBackground, True)
        t = QHBoxLayout(self.tyokalut)
        t.setContentsMargins(4, 2, 4, 2)
        t.setSpacing(4)
        t.addWidget(_Kahva(self))
        nimi_l = QLabel(nimi)
        nimi_l.setObjectName("Toissijainen")
        t.addWidget(nimi_l, 1)
        self.leveysnappi = self._nappi(t, "move-horizontal", _("Leveys (1–3 saraketta)"), self._seuraava_leveys)
        self.korkeusnappi = self._nappi(t, "move-vertical", _("Korkeus"), self._seuraava_korkeus)
        self.asetusnappi = self._nappi(t, "settings", _("Ruudun asetukset"), lambda: etusivu.avaa_ruudun_asetukset(self.id))
        self.poistonappi = self._nappi(t, "x", _("Poista ruutu"), lambda: etusivu.poista(self.id))
        self.korkeusnappi.setVisible(isinstance(ruutu, NakymaRuutu))
        self.asetusnappi.setVisible(paikka.tyyppi in RUUTUASETUKSET)
        v.addWidget(self.tyokalut)
        v.addWidget(ruutu)
        self.tyokalut.hide()

    def _nappi(self, rivi: QHBoxLayout, ikoni_nimi: str, vihje: str, toiminto: Callable) -> QPushButton:
        b = QPushButton()
        b.setIcon(ikoni(ikoni_nimi, teemat.nykyinen().teksti, 16))
        b.setToolTip(vihje)
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(toiminto)
        rivi.addWidget(b)
        return b

    def paivita_tekstit(self) -> None:
        p = self.etusivu.paikka(self.id)
        self.leveysnappi.setText(f"{p.leveys}/{SARAKKEET}")
        self.korkeusnappi.setText(_(KORKEUSNIMET.get(p.korkeus, p.korkeus)))

    def _seuraava_leveys(self) -> None:
        self.etusivu.aseta_leveys(self.id, self.etusivu.paikka(self.id).leveys % SARAKKEET + 1)

    def _seuraava_korkeus(self) -> None:
        nimet = list(KORKEUDET)
        nyt = self.etusivu.paikka(self.id).korkeus
        self.etusivu.aseta_korkeus(self.id, nimet[(nimet.index(nyt) + 1) % len(nimet)])

    def _merkitse(self, kohde: bool) -> None:
        self.setProperty("kohde", kohde)
        for w in (self, self.tyokalut):
            w.style().unpolish(w)
            w.style().polish(w)

    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasFormat(MIME) and self.etusivu.muokkaustila:
            self._merkitse(True)
            e.acceptProposedAction()

    def dragLeaveEvent(self, e) -> None:
        self._merkitse(False)

    def dropEvent(self, e) -> None:
        self._merkitse(False)
        siirrettava = bytes(e.mimeData().data(MIME)).decode()
        # Pudotus ruudun oikealle puoliskolle = sen jälkeen, vasemmalle = ennen.
        self.etusivu.siirra_suhteessa(siirrettava, self.id, e.position().x() > self.width() / 2)
        e.acceptProposedAction()


class RuutuAsetusDialogi(QDialog):
    def __init__(self, tyyppi: str, nykyiset: dict, yleiset: Asetukset, asiakas, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("{nimi} — ruudun asetukset").format(nimi=_(VALMIIT[tyyppi][0])))
        self.kentat: dict[str, QLineEdit | QComboBox] = {}
        lomake = QFormLayout(self)
        ohje = QLabel(_("Tyhjä kenttä = käytä yleisiä asetuksia."))
        ohje.setObjectName("Toissijainen")
        lomake.addRow(ohje)
        for avain, otsikko in RUUTUASETUKSET[tyyppi]:
            if avain == "guild":
                w = QComboBox()
                w.addItem(_("(yleinen asetus)"), "")
                if nykyiset.get("guild"):
                    w.addItem(nykyiset["guild"], nykyiset["guild"])
                    w.setCurrentIndex(1)
                self._haku = Taustahaku(asiakas, self)
                self._haku.hae("guildit", {}, lambda d, w=w: self._guildit(w, d), lambda _v: None)
            else:
                arvo = nykyiset.get(avain, "")
                w = QLineEdit(",".join(arvo) if isinstance(arvo, list) else str(arvo))
                yleinen = getattr(yleiset, avain, "")
                w.setPlaceholderText(",".join(yleinen) if isinstance(yleinen, list) else str(yleinen))
            lomake.addRow(_(otsikko), w)
            self.kentat[avain] = w
        napit = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        napit.accepted.connect(self.accept)
        napit.rejected.connect(self.reject)
        lomake.addRow(napit)

    def _guildit(self, w: QComboBox, data) -> None:
        valittu = w.currentData()
        w.clear()
        w.addItem(_("(yleinen asetus)"), "")
        for g in data or []:
            w.addItem(g.get("nimi", g.get("id")), g.get("id"))
        w.setCurrentIndex(max(0, w.findData(valittu)))

    def tulos(self) -> dict:
        t = {}
        for avain, w in self.kentat.items():
            arvo = w.currentData() if isinstance(w, QComboBox) else w.text().strip()
            if arvo:
                t[avain] = [o.strip().upper() for o in arvo.split(",") if o.strip()] if avain == "osakkeet" else arvo
        return t


class Etusivu(QWidget):
    muokkaus_vaihtui = Signal(bool)

    def __init__(self, paivitin: Paivitin, asetukset: Callable[[], Asetukset], asettelu: list[Paikka] | None = None,
                 tallenna: Callable[[list[Paikka]], None] | None = None, parent=None,
                 sallittu: Callable[[str], bool] | None = None):
        super().__init__(parent)
        self.setObjectName("Etusivu")
        self.setAcceptDrops(True)
        self.paivitin = paivitin
        self.asetukset = asetukset
        self._tallenna = tallenna or (lambda _p: None)
        self.paikat: list[Paikka] = list(asettelu) if asettelu is not None else oletus()
        self.ruudut: dict[str, Ruutu] = {}
        self.kehykset: dict[str, RuutuKehys] = {}
        self.muokkaustila = False
        self.asetusdialogi: RuutuAsetusDialogi | None = None
        # Avaimen oikeudet (oikeudet.py): kielletyt ruudut jäävät asetteluun mutta niitä ei luoda eikä haeta.
        self.sallittu: Callable[[str], bool] = sallittu or (lambda _t: True)

        ulko = QVBoxLayout(self)
        ulko.setContentsMargins(18, 18, 24, 24)
        ulko.setSpacing(14)
        self.muokkauspalkki = self._rakenna_muokkauspalkki()
        ulko.addWidget(self.muokkauspalkki)
        self.muokkauspalkki.hide()
        self.ruudukko = QGridLayout()
        self.ruudukko.setSpacing(18 - VARJOVARA)
        for s in range(SARAKKEET):
            self.ruudukko.setColumnStretch(s, 1)
        ulko.addLayout(self.ruudukko)
        ulko.addStretch(1)

        for p in self.paikat:
            if self.sallittu(p.tyyppi):
                self._luo(p)
        self._jarjesta()

        paivitin.valmis.connect(self._valmis)
        paivitin.virhe.connect(self._virhe)
        paivitin.yhteys_muuttui.connect(self._yhteys)
        teemat.muutos.teema_vaihtui.connect(self._teema_vaihtui)

    # --- rakentaminen ---
    def _rakenna_muokkauspalkki(self) -> QWidget:
        w = QWidget()
        w.setObjectName("Muokkauspalkki")
        w.setAttribute(Qt.WA_StyledBackground, True)
        h = QHBoxLayout(w)
        h.setContentsMargins(12, 8, 12, 8)
        ohje = QLabel(_("Muokkaustila: raahaa ruutuja kahvasta, säädä leveyttä ja korkeutta, poista rastista."))
        ohje.setWordWrap(True)
        h.addWidget(ohje, 1)
        self.lisaa_nappi = QPushButton(_("Lisää ruutu"))
        self.lisaa_nappi.setMenu(self.lisaa_valikko())
        self.oletus_nappi = QPushButton(_("Palauta oletus"))
        self.oletus_nappi.clicked.connect(self.palauta_oletus)
        self.valmis_nappi = QPushButton(_("Valmis"))
        self.valmis_nappi.clicked.connect(lambda: self.aseta_muokkaustila(False))
        for b in (self.lisaa_nappi, self.oletus_nappi, self.valmis_nappi):
            h.addWidget(b)
        self._varita_palkki()
        return w

    def _varita_palkki(self) -> None:
        t = teemat.nykyinen().teksti
        for b, n in ((self.lisaa_nappi, "plus"), (self.oletus_nappi, "rotate-ccw"), (self.valmis_nappi, "check")):
            b.setIcon(ikoni(n, t, 16))

    def lisaa_valikko(self) -> QMenu:
        m = QMenu(self)
        kor = teemat.nykyinen().korostus
        m.addSection(_("Etusivun ruudut"))
        for tyyppi, (nimi, ikoni_nimi) in VALMIIT.items():
            if self.sallittu(tyyppi):
                m.addAction(ikoni(ikoni_nimi, kor, 16), _(nimi)).setData(tyyppi)
        m.addSection(_("Ominaisuudet"))
        for _tunnus, otsikko, ikoni_nimi, osat in valikko():
            osat = [t for t in osat if self.sallittu(f"nakyma:{t}")]
            if not osat:
                continue
            kuva = ikoni(ikoni_nimi, kor, 16)
            if len(osat) == 1 and "/" not in osat[0]:
                m.addAction(kuva, otsikko).setData(f"nakyma:{osat[0]}")
            else:
                ali = m.addMenu(kuva, otsikko)
                for t in osat:
                    ali.addAction(ominaisuus(t).otsikko).setData(f"nakyma:{t}")
        m.triggered.connect(lambda a: a.data() and self.lisaa(a.data()))
        return m

    def paikka(self, id: str) -> Paikka:
        return next(p for p in self.paikat if p.id == id)

    def _params(self, id: str) -> dict:
        p = self.paikka(id)
        a, y = p.asetukset, self.asetukset()
        if p.tyyppi == "hsl":
            return {"pysakki": a["pysakki"], "linja": a.get("linja", "")} if a.get("pysakki") else {"pysakki": y.pysakki, "linja": y.linja}
        if p.tyyppi == "saa":
            return {"paikkakunta": a.get("paikkakunta") or y.paikkakunta, "seuraa": "1"}
        if p.tyyppi == "kurssit":
            return {"tickerit": ",".join(a.get("osakkeet") or y.osakkeet)}
        if p.tyyppi == "synttarit":
            return {"guild": a.get("guild") or y.guild}
        if p.tyyppi == "uutiset":
            return {"tyyppi": "uusimmat"}
        return {}

    def _luo(self, p: Paikka) -> None:
        if p.tyyppi.startswith("nakyma:"):
            om = ominaisuus(p.tyyppi.removeprefix("nakyma:"))
            nakyma = om.tehdas(self.paivitin.asiakas, self.asetukset)
            self._palauta_kentat(p, nakyma)
            ruutu: Ruutu = NakymaRuutu(om.koko_nimi, om.ikoni, nakyma)
            ruutu.aseta_korkeus(p.korkeus)
            nimi = om.koko_nimi
        else:
            luokka, polku, vali = VALMISRUUDUT[p.tyyppi]
            ruutu = luokka()
            nimi = _(VALMIIT[p.tyyppi][0])
            if polku:
                self.paivitin.rekisteroi(p.id, polku, lambda id=p.id: self._params(id), vali)
        self.ruudut[p.id] = ruutu
        self.kehykset[p.id] = RuutuKehys(self, p, ruutu, nimi)
        self.kehykset[p.id].tyokalut.setVisible(self.muokkaustila)

    def _palauta_kentat(self, p: Paikka, nakyma: QWidget) -> None:
        kentat = getattr(nakyma, "kentat", None)
        if not kentat:
            return
        for nimi, arvo in (p.asetukset.get("kentat") or {}).items():
            w = kentat.get(nimi)
            if isinstance(w, QLineEdit):
                w.setText(arvo)
            elif isinstance(w, QComboBox) and w.findData(arvo) >= 0:
                w.setCurrentIndex(w.findData(arvo))
        for w in kentat.values():
            if isinstance(w, QLineEdit):
                w.editingFinished.connect(lambda id=p.id: self._muista_kentat(id))
            else:
                w.currentIndexChanged.connect(lambda *_, id=p.id: self._muista_kentat(id))

    def _muista_kentat(self, id: str) -> None:
        r = self.ruudut.get(id)
        if not isinstance(r, NakymaRuutu) or not hasattr(r.nakyma, "parametrit"):
            return
        self.paikka(id).asetukset["kentat"] = {k: v for k, v in r.nakyma.parametrit().items() if v}
        self._tallenna(self.paikat)

    def _jarjesta(self) -> None:
        for k in self.kehykset.values():
            self.ruudukko.removeWidget(k)
        for p, rivi, sarake, lev in pakkaa([p for p in self.paikat if p.id in self.kehykset]):
            self.ruudukko.addWidget(self.kehykset[p.id], rivi, sarake, 1, lev)
            self.kehykset[p.id].paivita_tekstit()

    def _muuttui(self) -> None:
        self._jarjesta()
        self._tallenna(self.paikat)

    def _havita(self, id: str) -> None:
        self.paivitin.poista(id)
        k = self.kehykset.pop(id)
        self.ruudut.pop(id)
        self.ruudukko.removeWidget(k)
        k.hide()
        k.deleteLater()

    # --- muokkaus ---
    def aseta_muokkaustila(self, paalla: bool) -> None:
        self.muokkaustila = paalla
        self.muokkauspalkki.setVisible(paalla)
        for k in self.kehykset.values():
            k.tyokalut.setVisible(paalla)
        self.muokkaus_vaihtui.emit(paalla)

    def lisaa(self, tyyppi: str) -> str:
        id = uusi_id(self.paikat, tyyppi)
        p = Paikka(id, tyyppi, 2 if tyyppi.startswith("nakyma:") else 1)
        self.paikat.append(p)
        self._luo(p)
        self._muuttui()
        if id in self.paivitin._rek and self.paivitin.kaynnissa:
            self.paivitin.aloita(id)
        r = self.ruudut[id]
        if isinstance(r, NakymaRuutu) and self.isVisible():
            r.avattu()
        return id

    def poista(self, id: str) -> None:
        if id not in self.kehykset:
            return
        self._havita(id)
        self.paikat = [p for p in self.paikat if p.id != id]
        self._muuttui()

    def siirra(self, id: str, ennen: str | None) -> None:
        self.paikat = siirra(self.paikat, id, ennen)
        self._muuttui()

    def siirra_suhteessa(self, id: str, kohde: str, jalkeen: bool) -> None:
        if id == kohde or id not in self.kehykset:
            return
        if not jalkeen:
            return self.siirra(id, kohde)
        muut = [p.id for p in self.paikat if p.id != id]
        i = muut.index(kohde)
        self.siirra(id, muut[i + 1] if i + 1 < len(muut) else None)

    def aseta_leveys(self, id: str, leveys: int) -> None:
        self.paikka(id).leveys = max(1, min(SARAKKEET, leveys))
        self._muuttui()

    def aseta_korkeus(self, id: str, korkeus: str) -> None:
        self.paikka(id).korkeus = korkeus
        r = self.ruudut[id]
        if isinstance(r, NakymaRuutu):
            r.aseta_korkeus(korkeus)
        self._muuttui()

    def aseta_ruudun_asetukset(self, id: str, asetukset: dict) -> None:
        self.paikka(id).asetukset = dict(asetukset)
        self._tallenna(self.paikat)
        if id in self.paivitin._rek:
            self.paivitin.paivita_nyt(id)

    def avaa_ruudun_asetukset(self, id: str) -> None:
        p = self.paikka(id)
        self.asetusdialogi = RuutuAsetusDialogi(p.tyyppi, p.asetukset, self.asetukset(), self.paivitin.asiakas, self)
        self.asetusdialogi.accepted.connect(lambda: self.aseta_ruudun_asetukset(id, self.asetusdialogi.tulos()))
        self.asetusdialogi.open()

    def suodatin_muuttui(self) -> None:
        """Oikeudet vaihtuivat: kielletyt ruudut pois, nyt sallitut takaisin (asettelu ja järjestys säilyvät)."""
        for id in [id for id in self.kehykset if not self.sallittu(self.paikka(id).tyyppi)]:
            self._havita(id)
        uudet = [p.id for p in self.paikat if p.id not in self.kehykset and self.sallittu(p.tyyppi)]
        for id in uudet:
            self._luo(self.paikka(id))
        self._jarjesta()
        if self.paivitin.kaynnissa:
            for id in uudet:
                self.paivitin.aloita(id)
        self.lisaa_nappi.setMenu(self.lisaa_valikko())

    def palauta_oletus(self) -> None:
        for id in list(self.kehykset):
            self._havita(id)
        self.paikat = oletus()
        for p in self.paikat:
            if self.sallittu(p.tyyppi):
                self._luo(p)
        self._muuttui()
        if self.paivitin.kaynnissa:
            for id in self.ruudut:
                self.paivitin.aloita(id)

    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasFormat(MIME) and self.muokkaustila:
            e.acceptProposedAction()

    def dropEvent(self, e) -> None:  # tyhjään kohtaan pudotus = loppuun
        self.siirra(bytes(e.mimeData().data(MIME)).decode(), None)
        e.acceptProposedAction()

    # --- näkymärajapinta (pääikkuna) ---
    def _upotetut(self) -> list[NakymaRuutu]:
        return [r for r in self.ruudut.values() if isinstance(r, NakymaRuutu)]

    def avattu(self) -> None:
        for r in self._upotetut():
            r.avattu()

    def paivita(self) -> None:
        self.paivitin.paivita_nyt()
        for r in self._upotetut():
            r.paivita()

    def vaihda_asiakas(self, asiakas) -> None:
        for r in self._upotetut():
            r.vaihda_asiakas(asiakas)

    # --- teema ja päivittimen tulokset ---
    def _teema_vaihtui(self, *_) -> None:
        varita_kuvakkeet(self)
        self._varita_palkki()
        t = teemat.nykyinen().teksti
        for k in self.kehykset.values():
            for b, n in ((k.leveysnappi, "move-horizontal"), (k.korkeusnappi, "move-vertical"), (k.asetusnappi, "settings"), (k.poistonappi, "x")):
                b.setIcon(ikoni(n, t, 16))
        self.lisaa_nappi.setMenu(self.lisaa_valikko())

    def _yhteys(self, ok: bool, _viimeksi) -> None:
        for r in self.ruudut.values():
            r.aseta_vanhentunut(not ok)

    def _valmis(self, avain: str, data) -> None:
        r = self.ruudut.get(avain)
        if r is None or isinstance(r, NakymaRuutu):
            return
        tyyppi = self.paikka(avain).tyyppi
        if tyyppi == "nimipaivat":
            data = (data or {}).get("nimet", [])
        if tyyppi == "hsl":
            p = self._params(avain)
            r.aseta_otsikko(f"HSL · {p['pysakki']}" + (_(" · linja {linja}").format(linja=p["linja"]) if p.get("linja") else ""))
        r.aseta_data(data)

    def _virhe(self, avain: str, viesti: str, tyyppi: str) -> None:
        if tyyppi == "avain":  # sama syy kaikille ruuduille; päivitin ilmoittaa vain kerran
            for id, r in self.ruudut.items():
                if self.paikka(id).tyyppi != "kissa" and not isinstance(r, NakymaRuutu):
                    r.aseta_virhe(viesti)
            return
        r = self.ruudut.get(avain)
        if r is None:
            return
        if self.paikka(avain).tyyppi == "synttarit" and not self._params(avain)["guild"]:
            viesti = _("Valitse Discord-palvelin asetuksista")
        if tyyppi == "yhteys":
            viesti = _("Ei yhteyttä savuun")
        r.aseta_virhe(viesti)


class EtusivuSivu(QScrollArea):
    """Vieritettävä kääre, joka välittää näkymärajapinnan etusivulle."""

    def __init__(self, etusivu: Etusivu, parent=None):
        super().__init__(parent)
        self.etusivu = etusivu
        self.setWidgetResizable(True)
        self.setWidget(etusivu)

    def avattu(self) -> None:
        self.etusivu.avattu()

    def paivita(self) -> None:
        self.etusivu.paivita()

    def vaihda_asiakas(self, asiakas) -> None:
        self.etusivu.vaihda_asiakas(asiakas)
