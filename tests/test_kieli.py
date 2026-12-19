"""Käännökset: jokainen _()/N_()-merkitty teksti on käännetty englanniksi ja ruotsiksi,
eikä englanninkielisessä käyttöliittymässä näy suomenkielisiä tekstejä."""
import ast
import re
from pathlib import Path

import pytest
from PySide6.QtWidgets import QAbstractButton, QComboBox, QGroupBox, QLabel, QLineEdit, QListWidget, QMenu, QTabWidget, QTableWidget

from savupaneeli import kieli
from savupaneeli.kaannokset import en, sv

PAKETTI = Path(__file__).parent.parent / "savupaneeli"


def merkityt() -> set[str]:
    """Kaikki merkkijonovakiot, jotka annetaan suoraan _()- tai N_()-kutsulle."""
    tekstit = set()
    for tiedosto in PAKETTI.rglob("*.py"):
        if "kaannokset" in tiedosto.parts:
            continue
        for solmu in ast.walk(ast.parse(tiedosto.read_text(encoding="utf-8"))):
            if (isinstance(solmu, ast.Call) and isinstance(solmu.func, ast.Name) and solmu.func.id in ("_", "N_")
                    and solmu.args and isinstance(solmu.args[0], ast.Constant) and isinstance(solmu.args[0].value, str)):
                tekstit.add(solmu.args[0].value)
    return tekstit


def test_merkittyja_tekstejä_on():
    assert len(merkityt()) > 150


@pytest.mark.parametrize("taulu", [en.KAANNOKSET, sv.KAANNOKSET], ids=["en", "sv"])
def test_jokainen_teksti_kaannetty(taulu):
    puuttuvat = sorted(merkityt() - set(taulu))
    assert not puuttuvat, f"{len(puuttuvat)} kääntämättä, esim. {puuttuvat[:15]}"


@pytest.mark.parametrize("taulu", [en.KAANNOKSET, sv.KAANNOKSET], ids=["en", "sv"])
def test_ei_vanhentuneita_kaannoksia(taulu):
    ylimaaraiset = sorted(set(taulu) - merkityt())
    assert not ylimaaraiset, f"käännöksiä joita koodi ei käytä: {ylimaaraiset[:15]}"


@pytest.mark.parametrize("taulu", [en.KAANNOKSET, sv.KAANNOKSET], ids=["en", "sv"])
def test_paikkamerkit_sailyvat(taulu):
    for lahde, kaannos in taulu.items():
        assert set(re.findall(r"\{\w*\}", lahde)) == set(re.findall(r"\{\w*\}", kaannos)), lahde


def test_kielen_valinta():
    assert kieli.aseta_kieli("en") == "en" and kieli._("Asetukset") == en.KAANNOKSET["Asetukset"]
    assert kieli.aseta_kieli("sv") == "sv" and kieli._("Asetukset") == sv.KAANNOKSET["Asetukset"]
    assert kieli.aseta_kieli("fi") == "fi" and kieli._("Asetukset") == "Asetukset"
    assert kieli.aseta_kieli("") in kieli.KIELET


def nakyvat_tekstit(juuri) -> list[str]:
    tekstit = [juuri.windowTitle()]
    for w in juuri.findChildren(QLabel):
        tekstit.append(w.text())
    for w in juuri.findChildren(QAbstractButton):
        tekstit += [w.text(), w.toolTip()]
    for w in juuri.findChildren(QLineEdit):
        tekstit += [w.placeholderText(), w.toolTip()]
    for w in juuri.findChildren(QComboBox):
        tekstit += [w.itemText(i) for i in range(w.count())]
    for w in juuri.findChildren(QTabWidget):
        tekstit += [w.tabText(i) for i in range(w.count())]
    for w in juuri.findChildren(QListWidget):
        tekstit += [w.item(i).text() for i in range(w.count())]
    for w in juuri.findChildren(QTableWidget):
        tekstit += [w.horizontalHeaderItem(i).text() for i in range(w.columnCount()) if w.horizontalHeaderItem(i)]
    for w in juuri.findChildren(QGroupBox):
        tekstit.append(w.title())
    for m in juuri.findChildren(QMenu):
        for a in m.actions():
            tekstit.append(a.text())
            if a.menu():
                tekstit += [b.text() for b in a.menu().actions()]
    return [t for t in tekstit if t]


def test_englanninkielisessa_kayttoliittymassa_ei_suomea(qtbot):
    from savupaneeli.asetukset import Asetukset
    from savupaneeli.nakymat import rekisteroi_nakymat
    from savupaneeli.nakymat.asetukset_dialogi import AsetusDialogi
    from savupaneeli.paaikkuna import PaaIkkuna
    from stubit import StubAsiakas
    kieli.aseta_kieli("en")
    try:
        # Palvelimen tekstit (esim. sääkuvaus) jäävät suomeksi, joten stubin data ilman ääkkösiä:
        # näin testi löytää vain sovelluksen omat tekstit.
        from stubit import VASTAUKSET
        a = StubAsiakas({"saa": {**VASTAUKSET["saa"], "kuvaus": "Cloudy"}})
        w = PaaIkkuna(Asetukset(), "k", luo_asiakas=lambda *x: a, tallenna=lambda *x: None)
        rekisteroi_nakymat(w)
        qtbot.addWidget(w)
        w.show()
        w.etusivu.aseta_muokkaustila(True)
        w.etusivu.lisaa_nappi.setMenu(w.etusivu.lisaa_valikko())
        for id in ("nakyma:sahko", "nakyma:liikenne/junat", "nakyma:nimet/nimipaiva"):
            w.etusivu.lisaa(id)
        d = AsetusDialogi(Asetukset(), "k", a, w)
        qtbot.wait(300)
        tekstit = nakyvat_tekstit(w) + nakyvat_tekstit(d)
        from savupaneeli.kaannokset.en import KAANNOKSET
        kaantamatta = {k for k, v in KAANNOKSET.items() if k != v}
        suomea = sorted({t for t in tekstit if re.search(r"[äöÄÖ]", t) or t in kaantamatta})
        assert not suomea, suomea
        w.close()
    finally:
        kieli.aseta_kieli("fi")
