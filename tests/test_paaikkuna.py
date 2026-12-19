import time

from PySide6.QtWidgets import QApplication

from savupaneeli.asetukset import Asetukset
from savupaneeli.paaikkuna import PaaIkkuna
from savupaneeli.ruudut.pohja import Ruutu
from stubit import StubAsiakas


def ikkuna(qtbot, avain="k", asiakas=None):
    a = asiakas or StubAsiakas()
    w = PaaIkkuna(Asetukset(), avain, luo_asiakas=lambda palvelin, avain: a, tallenna=lambda *x: None)
    qtbot.addWidget(w)
    w.show()
    return w, a


def test_etusivulla_yhdeksan_ruutua_ja_ne_tayttyvat(qtbot):
    w, a = ikkuna(qtbot)
    assert len(w.etusivu.findChildren(Ruutu)) == 9
    qtbot.waitUntil(lambda: {p for p, _ in a.kutsut} >= {"hsl/lahdot", "saa", "kotilampo", "kurssit", "nimipaivat"}, timeout=3000)
    saa = [c for c in a.kutsut if c[0] == "saa"][0][1]
    assert saa == {"paikkakunta": "Helsinki", "seuraa": "1"}
    w.close()


def test_yhteyskatko_nakyy_ylapalkissa(qtbot):
    w, _ = ikkuna(qtbot)
    t = time.time() - 120
    w.paivitin.yhteys_muuttui.emit(False, t)
    assert "Ei yhteyttä savuun" in w.tila.text()
    assert all(r.property("vanhentunut") for r in w.etusivu.findChildren(Ruutu))
    w.paivitin.yhteys_muuttui.emit(True, time.time())
    assert w.tila.text() == "Yhdistetty"
    w.close()


def test_ilman_avainta_asetukset_aukeavat(qtbot):
    w, _ = ikkuna(qtbot, avain="")
    qtbot.waitUntil(lambda: w.asetusdialogi is not None and w.asetusdialogi.isVisible(), timeout=2000)
    w.asetusdialogi.reject()
    w.close()


def test_teeman_vaihto(qtbot):
    w, _ = ikkuna(qtbot)
    app = QApplication.instance()
    w.vaihda_teema("moderni")
    moderni = app.styleSheet()
    w.vaihda_teema("pinkki")
    assert app.styleSheet() != moderni
    assert w.asetukset.teema == "pinkki"
    w.close()


def test_lisaa_nakyma_valikkoon(qtbot):
    from PySide6.QtWidgets import QLabel
    w, _ = ikkuna(qtbot)
    n = w.valikko.count()
    w.lisaa_nakyma("testi", "Testi", "zap", QLabel("x"))
    assert w.valikko.count() == n + 1
    w.nayta("testi")
    assert w.pino.currentWidget().text() == "x"
    w.close()


def test_asetusdialogi_ei_jaadyta_hakuja(qtbot):
    import time as _t
    from savupaneeli.nakymat.asetukset_dialogi import AsetusDialogi

    def hidas(**p):
        _t.sleep(0.5)
        return [{"id": "9", "nimi": "Hidas"}]

    d = AsetusDialogi(Asetukset(), "k", StubAsiakas({"guildit": hidas}))
    qtbot.addWidget(d)
    alku = _t.monotonic()
    d._hae_guildit()
    assert _t.monotonic() - alku < 0.2
    qtbot.waitUntil(lambda: d.guild.findData("9") >= 0, timeout=3000)
