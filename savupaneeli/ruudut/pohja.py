"""Etusivun ruudun pohja: otsikkopalkki ikoneineen + sisältö, virhe- ja vanhentunut-tila."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLayout, QVBoxLayout,
                               QWidget)

from .. import teemat
from ..ikonit import pikselikartta
from ..kieli import _


def tyhjenna(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            tyhjenna(item.layout())


def label(teksti: str = "", nimi: str | None = None, sana: bool = False) -> QLabel:
    l = QLabel(teksti)
    if nimi:
        l.setObjectName(nimi)
    l.setWordWrap(sana)
    l.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return l


def kuvake(nimi: str, koko: int = 18, vari: str | None = None) -> QLabel:
    l = QLabel()
    l.setPixmap(pikselikartta(nimi, vari or teemat.nykyinen().korostus, koko))
    l.setFixedSize(koko, koko)
    l.setProperty("ikoni", nimi)
    l.setProperty("ikoni_koko", koko)
    return l


def varita_kuvakkeet(juuri: QWidget) -> None:
    """Teeman vaihtuessa kuvakkeet piirretään uudelleen uudella korostusvärillä."""
    t = teemat.nykyinen()
    for l in juuri.findChildren(QLabel):
        nimi = l.property("ikoni")
        if nimi:
            vari = l.property("ikoni_vari") or (t.otsikkoteksti if l.property("otsikkoikoni") else t.korostus)
            l.setPixmap(pikselikartta(nimi, vari, int(l.property("ikoni_koko") or 18)))


class Ruutu(QFrame):
    def __init__(self, otsikko: str, ikoni_nimi: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Ruutu")
        self.setProperty("vanhentunut", False)
        ulko = QVBoxLayout(self)
        ulko.setContentsMargins(0, 0, 0, 0)
        ulko.setSpacing(0)

        palkki = QWidget()
        palkki.setObjectName("RuutuOtsikko")
        palkki.setAttribute(Qt.WA_StyledBackground, True)
        pl = QHBoxLayout(palkki)
        pl.setContentsMargins(10, 5, 10, 5)
        pl.setSpacing(7)
        self._ikoni = kuvake(ikoni_nimi, 18, teemat.nykyinen().otsikkoteksti)
        self._ikoni.setProperty("otsikkoikoni", True)
        self._otsikko = QLabel(otsikko)
        pl.addWidget(self._ikoni)
        pl.addWidget(self._otsikko, 1)
        ulko.addWidget(palkki)

        runko = QWidget()
        self.runko = QVBoxLayout(runko)
        self.runko.setContentsMargins(12, 10, 12, 12)
        self.runko.setSpacing(4)
        ulko.addWidget(runko, 1)

        self._virhe = label("", "Virhe", sana=True)
        self._virhe.hide()
        ulko.addWidget(self._virhe)
        self._virhe.setContentsMargins(12, 0, 12, 10)

        self._sisalto = QVBoxLayout()
        self._sisalto.setSpacing(4)
        self.runko.addLayout(self._sisalto)
        self.runko.addStretch(1)
        self._lataa = label(_("Ladataan…"), "Toissijainen")
        self._sisalto.addWidget(self._lataa)

        teemat.muutos.teema_vaihtui.connect(self._teema_vaihtui)
        self._teema_vaihtui(teemat.nykyinen())

    @property
    def sisalto(self) -> QVBoxLayout:
        return self._sisalto

    def aseta_otsikko(self, teksti: str) -> None:
        self._otsikko.setText(teksti)

    def _teema_vaihtui(self, t: teemat.Teema) -> None:
        if t.varjo:
            v = QGraphicsDropShadowEffect(self)
            v.setBlurRadius(0)
            v.setOffset(5, 5)
            v.setColor(QColor(t.varjo))
            self.setGraphicsEffect(v)
        else:
            self.setGraphicsEffect(None)
        varita_kuvakkeet(self)

    def aseta_data(self, data: Any, **kw: Any) -> None:
        self._virhe.hide()
        tyhjenna(self._sisalto)
        self.piirra(data, **kw)
        varita_kuvakkeet(self)

    def piirra(self, data: Any) -> None:  # aliluokat
        raise NotImplementedError

    def aseta_virhe(self, viesti: str) -> None:
        self._virhe.setText(viesti)
        self._virhe.show()

    def aseta_vanhentunut(self, vanha: bool) -> None:
        self.setProperty("vanhentunut", vanha)
        self.style().unpolish(self)
        self.style().polish(self)
        for l in self.findChildren(QLabel):
            l.style().unpolish(l)
            l.style().polish(l)
