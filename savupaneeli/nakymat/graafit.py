"""pyqtgraph-apu: teeman väreillä piirretty graafi."""
from __future__ import annotations

import pyqtgraph as pg

from .. import teemat


class Graafi(pg.PlotWidget):
    def __init__(self, aika_akseli: bool = False, parent=None):
        super().__init__(parent, axisItems={"bottom": pg.DateAxisItem()} if aika_akseli else None)
        self.setBackground(None)
        self.setStyleSheet("background: transparent; border: none;")
        self.showGrid(x=False, y=True, alpha=0.15)
        self.setMouseEnabled(False, False)
        self.setMenuEnabled(False)
        self.hideButtons()
        teemat.muutos.teema_vaihtui.connect(self.varita)
        self.varita()

    def varita(self, *_) -> None:
        t = teemat.nykyinen()
        for akseli in ("left", "bottom"):
            self.getAxis(akseli).setTextPen(t.teksti)
            self.getAxis(akseli).setPen(t.toissijainen)
