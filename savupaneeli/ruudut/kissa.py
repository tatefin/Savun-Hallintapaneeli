"""Savu-kissa kuten savu.dy.fi:n etusivulla: kissatietokone käynnistyy, Savu herää ja sitä voi silittää."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from ..kieli import N_, _
from .pohja import Ruutu, tyhjenna

RIVIT = ["SAVU_OS v2.6", N_("lataa nimipäivät…"), N_("tervetuloa, komentaja")]
UNI, HEREILLA, SILITETTY = "😴", "🐱", "😻"
SILITYS_MS = 1400
# Twemoji (COLR) ensin: Qt ei piirrä Noto Color Emojin bittikarttaglyfejä tässä koossa.
EMOJIFONTIT = ["Twemoji", "Noto Color Emoji", "Segoe UI Emoji"]
MERKKI_MS = 38


class _Naama(QLabel):
    def __init__(self, kissa: "KissaRuutu"):
        super().__init__(UNI)
        self.kissa = kissa
        self.setObjectName("KissaNaama")
        self.setAlignment(Qt.AlignCenter)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(_("Silitä Savua"))
        f = QFont()
        f.setFamilies(EMOJIFONTIT)
        f.setPointSize(34)
        self.setFont(f)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self.kissa.silita()


class KissaRuutu(Ruutu):
    def __init__(self, kaynnistysaika_ms: int = 3100, parent=None):
        super().__init__("Savu", "cpu", parent)
        tyhjenna(self.sisalto)
        self._kerrat = 0
        self._heratty = False

        naytto = QFrame()
        naytto.setObjectName("KissaNaytto")
        naytto.setStyleSheet("#KissaNaytto { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #3a1f4d, stop:1 #23132f);"
                             " border: 2px solid #3a0f2c; }"
                             " #KissaNaytto QLabel { color: #ffd9ef; background: transparent; font-family: 'IBM Plex Mono'; font-size: 9pt; }"
                             " #KissaNaytto QLabel#KissaNaama { font-family: 'Twemoji', 'Noto Color Emoji'; font-size: 34pt; }")
        v = QVBoxLayout(naytto)
        v.setContentsMargins(10, 6, 10, 8)
        v.setSpacing(2)
        ylarivi = QHBoxLayout()
        ylarivi.addStretch(1)
        self.kello = QLabel("")
        ylarivi.addWidget(self.kello)
        v.addLayout(ylarivi)
        self.naama = _Naama(self)
        v.addWidget(self.naama)
        self.rivit = [QLabel("") for _r in RIVIT]
        self._tekstit = [_(r) for r in RIVIT]
        for l in self.rivit:
            v.addWidget(l)
        self.purr = QLabel("")
        self.purr.setAlignment(Qt.AlignRight)
        self.purr.setStyleSheet("color: #ff4fa3; font-weight: 600;")
        v.addWidget(self.purr)
        self.sisalto.addWidget(naytto)

        # Käynnistysjärjestys suhteessa kokonaisaikaan kuten sivulla (0,3 s / 0,85 s / 2,4 s / 3,1 s).
        k = kaynnistysaika_ms / 3100
        for i, alku in enumerate((300, 850, 2400)):
            QTimer.singleShot(int(alku * k), self, lambda i=i: self._kirjoita(i, 0))
        QTimer.singleShot(int(1500 * k), self, lambda: self._palkki(0))
        QTimer.singleShot(kaynnistysaika_ms, self, self._herata)
        self._kello = QTimer(self)
        self._kello.timeout.connect(self._paivita_kello)
        self._kello.start(1000)
        self._palautus = QTimer(self)
        self._palautus.setSingleShot(True)
        self._palautus.timeout.connect(lambda: self.naama.setText(HEREILLA if self._heratty else UNI))

    def piirra(self, data) -> None:  # ei dataa — ruutu elää omillaan
        pass

    def _kirjoita(self, i: int, n: int) -> None:
        teksti = self._tekstit[i]
        self.rivit[i].setText(("> " if i else "") + teksti[:n] + (self.rivit[i].property("palkki") or ""))
        if n < len(teksti):
            QTimer.singleShot(MERKKI_MS, self, lambda: self._kirjoita(i, n + 1))
        elif i == len(RIVIT) - 1:
            self.rivit[i].setText(self.rivit[i].text() + " ▌")

    def _palkki(self, n: int) -> None:
        self.rivit[1].setProperty("palkki", " " + "█" * n + "░" * (8 - n))
        self.rivit[1].setText("> " + self._tekstit[1] + self.rivit[1].property("palkki"))
        if n < 8:
            QTimer.singleShot(100, self, lambda: self._palkki(n + 1))

    def _herata(self) -> None:
        self._heratty = True
        if self.naama.text() == UNI:
            self.naama.setText(HEREILLA)
        self._paivita_kello()

    def _paivita_kello(self) -> None:
        if self._heratty:
            nyt = datetime.now()
            self.kello.setText(nyt.strftime("%H") + (":" if nyt.second % 2 == 0 else " ") + nyt.strftime("%M"))

    def silita(self) -> None:
        self._kerrat += 1
        self.naama.setText(SILITETTY)
        self.purr.setText("> purrr" + (f" ×{self._kerrat}" if self._kerrat > 1 else "") )
        self._palautus.start(SILITYS_MS)
