"""Pythonin syklinen roskienkeruu vain pääsäikeessä.

Python 3.12+ ajaa automaattisen keruun siinä säikeessä, joka sattuu ylittämään kynnyksen, myös
taustahakujen säikeissä. Jos kerättävässä syklissä on Qt-widget, sen purkaja ajetaan silloin
taustasäikeessä: se ottaa Qt:n sisäisen lukon ja jää odottamaan GIL:iä, jota pääsäie pitää samalla
kun se odottaa samaa lukkoa → sovellus jumittuu. Siksi automaattinen keruu kytketään pois ja
kerätään ajastimella pääsäikeessä samoilla sukupolvikynnyksillä."""
from __future__ import annotations

import gc

from PySide6.QtCore import QObject, QTimer


class Roskienkeruu(QObject):
    def __init__(self, vali_ms: int = 1000, parent: QObject | None = None):
        super().__init__(parent)
        self._oli_paalla = gc.isenabled()
        gc.disable()
        self._ajastin = QTimer(self)
        self._ajastin.timeout.connect(self.keraa)
        self._ajastin.start(vali_ms)

    def keraa(self) -> None:
        maarat, kynnykset = gc.get_count(), gc.get_threshold()
        sukupolvi = -1
        for i in range(min(len(maarat), len(kynnykset))):
            if kynnykset[i] and maarat[i] > kynnykset[i]:
                sukupolvi = i
        # Aina vähintään nuorin sukupolvi: taustasäikeissä syntyneet syklit eivät saa jäädä odottamaan.
        gc.collect(max(sukupolvi, 0))

    def lopeta(self) -> None:
        self._ajastin.stop()
        if self._oli_paalla:
            gc.enable()
