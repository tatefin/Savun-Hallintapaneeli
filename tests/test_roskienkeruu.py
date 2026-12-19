"""Roskienkeruu vain pääsäikeessä: Pythonin syklinen GC voi muuten käynnistyä taustasäikeessä ja tuhota
Qt-widgettejä siellä, mikä lukitsee sovelluksen (GIL vs. Qt:n sisäinen lukko)."""
import gc
import threading

from savupaneeli.roskienkeruu import Roskienkeruu


class _Sykli:
    def __init__(self, kirjaa):
        self.itse, self.kirjaa = self, kirjaa

    def __del__(self):
        self.kirjaa(threading.current_thread() is threading.main_thread())


def test_automaattinen_gc_pois_ja_syklit_kerataan_paasaikeessa(qtbot):
    ennen = gc.isenabled()
    keraaja = Roskienkeruu(vali_ms=50)
    try:
        assert not gc.isenabled()  # automaattinen keruu voisi käynnistyä missä säikeessä tahansa
        paasaikeessa = []
        s = threading.Thread(target=lambda: _Sykli(paasaikeessa.append))
        s.start()
        s.join()
        qtbot.waitUntil(lambda: len(paasaikeessa) == 1, timeout=2000)
        assert paasaikeessa == [True]
    finally:
        keraaja.lopeta()
    assert gc.isenabled() == ennen  # lopeta palauttaa aiemman tilan
