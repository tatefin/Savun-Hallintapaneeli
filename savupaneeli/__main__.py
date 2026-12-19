"""Käynnistys: python -m savupaneeli"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import kieli, teemat
from .asettelu import lue_asettelu, tallenna_asettelu
from .asetukset import lue_asetukset, lue_avain, tallenna_asetukset, tallenna_avain
from .asiakas import SavuAsiakas
from .nakymat import rekisteroi_nakymat
from .paaikkuna import PaaIkkuna
from .roskienkeruu import Roskienkeruu

KUVAKE = Path(__file__).parent / "resurssit" / "sovellus.svg"


def tallenna(asetukset, avain: str) -> None:
    tallenna_asetukset(asetukset)
    try:
        tallenna_avain(avain)
    except Exception as e:  # noqa: BLE001 — avainnippu ei aina käytettävissä
        print(f"API-avaimen tallennus avainnippuun epäonnistui: {e}", file=sys.stderr)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Savun hallintapaneeli")
    app.setOrganizationName("savu")
    app.setDesktopFileName("savu-hallintapaneeli")
    app.setWindowIcon(QIcon(str(KUVAKE)))
    Roskienkeruu(parent=app)  # GC vain pääsäikeessä, ks. roskienkeruu.py
    asetukset = lue_asetukset()
    kaytetty = kieli.aseta_kieli(asetukset.kieli)
    # Qt:n omat tekstit (tiedostodialogit, kontekstivalikot) samalla kielellä
    kaannin = QTranslator(app)
    if kaannin.load(f"qtbase_{kaytetty}", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(kaannin)
    teemat.kayta_teema(app, asetukset.teema)
    ikkuna = PaaIkkuna(asetukset, lue_avain(), luo_asiakas=SavuAsiakas, tallenna=tallenna,
                       asettelu=lue_asettelu(), tallenna_asettelu=tallenna_asettelu)
    rekisteroi_nakymat(ikkuna)
    ikkuna.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
