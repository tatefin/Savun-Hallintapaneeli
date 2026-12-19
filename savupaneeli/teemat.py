"""Kolme teemaa: SAVU_OS pinkki (oletus), SAVU_OS violetti ja moderni tumma."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

from .kieli import N_

FONTIT = Path(__file__).parent / "resurssit" / "fontit"


@dataclass(frozen=True)
class Teema:
    nimi: str
    nayttonimi: str
    tausta: str
    paneeli: str
    teksti: str
    toissijainen: str
    otsikkopalkki: str
    otsikkoteksti: str
    korostus: str
    reuna: str
    varjo: str | None          # kova offset-varjo (SAVU_OS); None = ei varjoa
    nousu: str
    lasku: str
    valikko: str
    valittu: str
    valittu_teksti: str
    kulmat_pyoreat: bool
    otsikkofontti: str
    leipafontti: str


TEEMAT: dict[str, Teema] = {
    "pinkki": Teema("pinkki", N_("SAVU_OS pinkki"), tausta="#ffe4f1", paneeli="#ffffff", teksti="#3a0f2c", toissijainen="#8a5a78",
                    otsikkopalkki="#ff8cc6", otsikkoteksti="#3a0f2c", korostus="#c4127a", reuna="#3a0f2c", varjo="#3a0f2c",
                    nousu="#13804b", lasku="#c4122f", valikko="#fff0f7", valittu="#ff4fa3", valittu_teksti="#ffffff",
                    kulmat_pyoreat=False, otsikkofontti="Pixelify Sans", leipafontti="IBM Plex Sans"),
    "violetti": Teema("violetti", N_("SAVU_OS violetti"), tausta="#140a20", paneeli="#22123a", teksti="#f3e6ff", toissijainen="#b59cd6",
                      otsikkopalkki="#7b3fe4", otsikkoteksti="#ffffff", korostus="#5ce1ff", reuna="#c9a6ff", varjo="#ff4fa3",
                      nousu="#5cf2a0", lasku="#ff6b8b", valikko="#0f0717", valittu="#7b3fe4", valittu_teksti="#ffffff",
                      kulmat_pyoreat=False, otsikkofontti="Pixelify Sans", leipafontti="IBM Plex Sans"),
    "moderni": Teema("moderni", N_("Moderni tumma"), tausta="#16181d", paneeli="#22262e", teksti="#e7e9ee", toissijainen="#9aa3b2",
                     otsikkopalkki="#22262e", otsikkoteksti="#9aa3b2", korostus="#4f9bff", reuna="#22262e", varjo=None,
                     nousu="#3ecf8e", lasku="#ff6b6b", valikko="#1d2026", valittu="#2d6cdf", valittu_teksti="#ffffff",
                     kulmat_pyoreat=True, otsikkofontti="IBM Plex Sans", leipafontti="IBM Plex Sans"),
}
OLETUS = "pinkki"


class _Muutos(QObject):
    teema_vaihtui = Signal(object)


muutos = _Muutos()
_nykyinen: Teema = TEEMAT[OLETUS]
_fontit_ladattu = False


def nykyinen() -> Teema:
    return _nykyinen


def _lataa_fontit() -> None:
    global _fontit_ladattu
    if _fontit_ladattu:
        return
    for f in FONTIT.glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    _fontit_ladattu = True


def rgba(hex_vari: str, alfa: float) -> str:
    h = hex_vari.lstrip("#")
    return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alfa})"


def qss(t: Teema) -> str:
    sade = 14 if t.kulmat_pyoreat else 0
    pieni = 8 if t.kulmat_pyoreat else 0
    reunus = "none" if t.kulmat_pyoreat else f"2px solid {t.reuna}"
    return f"""
QWidget {{ color: {t.teksti}; font-family: "{t.leipafontti}"; font-size: 10.5pt; }}
QMainWindow, #Tausta, QDialog {{ background: {t.tausta}; }}
QScrollArea, #Etusivu, QStackedWidget > QWidget {{ background: transparent; border: none; }}
#Valikko {{ background: {t.valikko}; border: none; border-right: {reunus}; padding: 8px; outline: 0; }}
#Valikko::item {{ padding: 7px 10px; margin: 1px 0; border-radius: {pieni}px; }}
#Valikko::item:selected {{ background: {t.valittu}; color: {t.valittu_teksti}; }}
#Valikko::item:hover:!selected {{ background: {rgba(t.otsikkopalkki, 0.35)}; }}
#Ruutu {{ background: {t.paneeli}; border: {reunus}; border-radius: {sade}px; }}
#RuutuOtsikko {{ background: {t.otsikkopalkki}; border: none; border-bottom: {reunus};
    border-top-left-radius: {sade}px; border-top-right-radius: {sade}px; }}
#RuutuOtsikko QLabel {{ color: {t.otsikkoteksti}; font-family: "{t.otsikkofontti}"; font-size: 11.5pt; font-weight: 600; background: transparent; }}
#Ruutu QLabel {{ background: transparent; }}
#Iso {{ font-family: "{t.otsikkofontti}"; font-size: 24pt; font-weight: 700; color: {t.korostus}; }}
#Toissijainen, #Ruutu[vanhentunut="true"] QLabel {{ color: {t.toissijainen}; }}
#Virhe {{ color: {t.lasku}; }}
#Nousu {{ color: {t.nousu}; font-weight: 600; }}
#Lasku {{ color: {t.lasku}; font-weight: 600; }}
#Linja {{ font-weight: 700; font-family: "{t.otsikkofontti}"; color: {t.korostus}; }}
#Ylapalkki {{ background: {t.valikko}; border-bottom: {reunus}; }}
#Otsikko {{ font-family: "{t.otsikkofontti}"; font-size: 15pt; font-weight: 700; }}
QPushButton {{ background: {t.paneeli}; border: {reunus if not t.kulmat_pyoreat else '1px solid ' + t.toissijainen}; border-radius: {pieni}px; padding: 5px 12px; }}
QPushButton:hover {{ background: {t.otsikkopalkki}; color: {t.otsikkoteksti}; }}
QPushButton:pressed {{ background: {t.valittu}; color: {t.valittu_teksti}; }}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateTimeEdit {{ background: {t.paneeli}; border: 1px solid {t.toissijainen};
    border-radius: {pieni}px; padding: 4px 6px; selection-background-color: {t.valittu}; }}
QTableView, QTreeView, QListView#Lista {{ background: {t.paneeli}; alternate-background-color: {t.tausta}; border: {reunus};
    border-radius: {pieni}px; gridline-color: {t.tausta}; selection-background-color: {t.valittu}; selection-color: {t.valittu_teksti}; }}
QHeaderView::section {{ background: {t.otsikkopalkki}; color: {t.otsikkoteksti}; border: none; padding: 4px 6px; font-weight: 600; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: {t.paneeli}; padding: 6px 14px; margin-right: 4px; border: {reunus};
    border-top-left-radius: {pieni}px; border-top-right-radius: {pieni}px; }}
QTabBar::tab:selected {{ background: {t.valittu}; color: {t.valittu_teksti}; }}
QCheckBox::indicator {{ width: 14px; height: 14px; }}
QToolTip {{ background: {t.paneeli}; color: {t.teksti}; border: 1px solid {t.reuna}; }}
QMenu {{ background: {t.paneeli}; color: {t.teksti}; border: {reunus}; padding: 4px; }}
QMenu::item {{ padding: 5px 18px 5px 10px; }}
QMenu::item:selected {{ background: {t.valittu}; color: {t.valittu_teksti}; }}
QMenu::section {{ color: {t.toissijainen}; padding: 6px 10px 2px 10px; font-weight: 600; }}
#Muokkauspalkki {{ background: {t.valikko}; border: 2px dashed {t.korostus}; border-radius: {pieni}px; }}
#RuutuTyokalut {{ background: {t.valikko}; border: 1px dashed {t.korostus}; border-radius: {pieni}px; }}
#RuutuTyokalut QPushButton {{ padding: 2px 8px; }}
#RuutuKehys[kohde="true"] #RuutuTyokalut {{ background: {t.valittu}; }}
#Kahva {{ background: transparent; }}
"""


def kayta_teema(app: QApplication, nimi: str) -> Teema:
    global _nykyinen
    _lataa_fontit()
    _nykyinen = TEEMAT.get(nimi, TEEMAT[OLETUS])
    app.setStyleSheet(qss(_nykyinen))
    muutos.teema_vaihtui.emit(_nykyinen)
    return _nykyinen
