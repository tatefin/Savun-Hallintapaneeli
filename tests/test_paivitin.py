import threading
import time

from savupaneeli.asiakas import AvainVirhe, YhteysVirhe
from savupaneeli.paivitin import Paivitin


class StubAsiakas:
    def __init__(self, vastaus=None, viive=0.0):
        self.vastaus = vastaus if vastaus is not None else {"x": 1}
        self.viive = viive
        self.kutsut = 0
        self.lukko = threading.Lock()

    def hae(self, polku, **params):
        with self.lukko:
            self.kutsut += 1
        if self.viive:
            time.sleep(self.viive)
        if isinstance(self.vastaus, Exception):
            raise self.vastaus
        return self.vastaus


def test_onnistuminen_emitoi_valmis(qtbot):
    p = Paivitin(StubAsiakas({"a": 1}))
    p.rekisteroi("saa", "saa", lambda: {"paikkakunta": "X"}, 600)
    with qtbot.waitSignal(p.valmis, timeout=3000) as s:
        p.paivita_nyt("saa")
    assert s.args == ["saa", {"a": 1}]
    assert p.viimeisin["saa"] == {"a": 1}
    p.pysayta()


def test_yhteysvirhe_sailyttaa_viimeisimman_ja_kertoo_edellisen_onnistumisen(qtbot):
    a = StubAsiakas({"a": 1})
    p = Paivitin(a)
    p.rekisteroi("saa", "saa", lambda: {}, 600)
    with qtbot.waitSignal(p.valmis, timeout=3000):
        p.paivita_nyt("saa")
    onnistui = p.viimeksi_ok
    a.vastaus = YhteysVirhe("poikki")
    with qtbot.waitSignal(p.yhteys_muuttui, timeout=3000) as s:
        p.paivita_nyt("saa")
    assert s.args == [False, onnistui]
    assert p.viimeisin["saa"] == {"a": 1}
    p.pysayta()


def test_avainvirhe_emitoidaan_kerran_perakkaisilla(qtbot):
    p = Paivitin(StubAsiakas(AvainVirhe("väärä")))
    p.rekisteroi("a", "a", lambda: {}, 600)
    p.rekisteroi("b", "b", lambda: {}, 600)
    tyypit = []
    p.virhe.connect(lambda avain, viesti, tyyppi: tyypit.append(tyyppi))
    for avain in ("a", "b", "a"):
        with qtbot.waitSignal(p.haku_paattyi, timeout=3000):
            p.paivita_nyt(avain)
    assert tyypit.count("avain") == 1
    p.pysayta()


def test_samaa_avainta_ei_haeta_paallekkain(qtbot):
    a = StubAsiakas({"a": 1}, viive=0.3)
    p = Paivitin(a)
    p.rekisteroi("hidas", "hidas", lambda: {}, 600)
    with qtbot.waitSignal(p.valmis, timeout=3000):
        p.paivita_nyt("hidas")
        p.paivita_nyt("hidas")
    qtbot.wait(400)
    assert a.kutsut == 1
    p.pysayta()


def test_ajastin_hakee_valein(qtbot):
    a = StubAsiakas({"a": 1})
    p = Paivitin(a)
    p.rekisteroi("nopea", "nopea", lambda: {}, 0.1)
    p.kaynnista()
    qtbot.waitUntil(lambda: a.kutsut >= 2, timeout=3000)
    p.pysayta()


def test_aloita_yksittainen_kaynnistyksen_jalkeen(qtbot):
    a = StubAsiakas()
    p = Paivitin(a)
    p.rekisteroi("x", "saa", lambda: {}, 60)
    p.kaynnista()
    qtbot.waitUntil(lambda: a.kutsut == 1, timeout=2000)
    p.rekisteroi("y", "kotilampo", lambda: {}, 60)
    p.aloita("y")
    qtbot.waitUntil(lambda: a.kutsut == 2, timeout=2000)
    qtbot.wait(100)
    assert a.kutsut == 2   # muita ei haettu uudelleen
    assert p._rek["y"].ajastin.isActive()


def test_muuttuneet_parametrit_kesken_haun_haetaan_uudelleen(qtbot):
    a = StubAsiakas(viive=0.2)
    p = Paivitin(a)
    arvo = {"pysakki": "Kamppi"}
    p.rekisteroi("hsl", "hsl/lahdot", lambda: dict(arvo), 60)
    p.paivita_nyt("hsl")
    arvo["pysakki"] = "Pasila"
    p.paivita_nyt("hsl")
    qtbot.waitUntil(lambda: a.kutsut == 2, timeout=3000)


def _tuhoa(qtbot, olio):
    import shiboken6
    alku = time.monotonic()
    shiboken6.delete(olio)
    return time.monotonic() - alku


def test_taustahaun_tuhoaminen_kesken_haun_ei_jumita_eika_kaada(qtbot):
    from PySide6.QtWidgets import QWidget
    from savupaneeli.paivitin import Taustahaku
    vanhempi = QWidget()
    h = Taustahaku(StubAsiakas({"a": 1}, viive=0.5), vanhempi)
    kutsutut = []
    h.hae("x", {}, kutsutut.append, kutsutut.append)
    time.sleep(0.05)  # haku käynnissä taustasäikeessä
    assert _tuhoa(qtbot, vanhempi) < 0.2   # ei odota hakua loppuun
    qtbot.wait(700)                        # haku valmistuu tuhotulle vastaanottajalle
    assert kutsutut == []


def test_paivittimen_tuhoaminen_kesken_haun_ei_jumita_eika_kaada(qtbot):
    p = Paivitin(StubAsiakas({"a": 1}, viive=0.5))
    p.rekisteroi("saa", "saa", lambda: {}, 600)
    p.paivita_nyt("saa")
    time.sleep(0.05)
    assert _tuhoa(qtbot, p) < 0.2
    qtbot.wait(700)
