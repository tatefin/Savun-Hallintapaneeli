"""Lucide-SVG-ikonit (ISC) teeman värillä. Ei emojeja käyttöliittymässä."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

IKONIT = Path(__file__).parent / "resurssit" / "ikonit"


@lru_cache(maxsize=None)
def _svg(nimi: str) -> str:
    polku = IKONIT / f"{nimi}.svg"
    if not polku.exists():
        polku = IKONIT / "alert.svg"
    return polku.read_text(encoding="utf-8")


@lru_cache(maxsize=512)
def pikselikartta(nimi: str, vari: str, koko: int = 20, skaala: float = 2.0) -> QPixmap:
    renderoija = QSvgRenderer(QByteArray(_svg(nimi).replace("currentColor", vari).encode()))
    px = QPixmap(int(koko * skaala), int(koko * skaala))
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    renderoija.render(p)
    p.end()
    px.setDevicePixelRatio(skaala)
    return px


def ikoni(nimi: str, vari: str, koko: int = 20) -> QIcon:
    return QIcon(pikselikartta(nimi, vari, koko))


# weatherapi.com-säätilakoodi → ikoni
_LUMI = {1066, 1114, 1117, 1210, 1213, 1216, 1219, 1222, 1225, 1255, 1258, 1069, 1072, 1168, 1171, 1198, 1201,
         1204, 1207, 1237, 1249, 1252, 1261, 1264}
_SADE = {1186, 1189, 1192, 1195, 1240, 1243, 1246}
_TIHKU = {1063, 1150, 1153, 1180, 1183}
_SUMU = {1030, 1135, 1147}
_UKKONEN = {1087, 1273, 1276, 1279, 1282}


def saaikoni(koodi: int | None, paiva: bool = True) -> str:
    if koodi == 1000:
        return "sun" if paiva else "moon"
    if koodi == 1003:
        return "cloud-sun" if paiva else "cloud-moon"
    if koodi in _UKKONEN:
        return "cloud-lightning"
    if koodi in _LUMI:
        return "cloud-snow"
    if koodi in _SADE:
        return "cloud-rain"
    if koodi in _TIHKU:
        return "cloud-drizzle"
    if koodi in _SUMU:
        return "cloud-fog"
    return "cloud"
