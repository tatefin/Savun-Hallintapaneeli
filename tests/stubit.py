"""Testien yhteinen stub-asiakas."""
import threading

from savupaneeli.asiakas import ApiVirhe

VASTAUKSET = {
    "hsl/lahdot": [],
    "saa": {"paikka": "Tampere", "lampo": -4.2, "kuvaus": "Pilvistä", "koodi": 1006, "paiva": True, "tuuliMs": 3.0, "tunnit": []},
    "kotilampo": {"nyt": {"ts": 1700003600, "arvo": 21.6}, "pisteet": [{"ts": 1700003600, "arvo": 21.6}]},
    "kurssit": [{"ticker": "BTC-USD", "nimi": "Bitcoin", "hinta": 94210, "muutos": 5, "muutosProsentti": 0.1, "valuutta": "USD"}],
    "nimipaivat": {"nimet": ["Aapo"]},
    "synttarit": [],
    "guildit": [{"id": "1", "nimi": "Savu"}],
}


class StubAsiakas:
    def __init__(self, vastaukset=None):
        self.vastaukset = {**VASTAUKSET, **(vastaukset or {})}
        self.kutsut = []
        self.lukko = threading.Lock()

    def hae(self, polku, **params):
        with self.lukko:
            self.kutsut.append((polku, params))
        v = self.vastaukset.get(polku)
        if isinstance(v, Exception):
            raise v
        if v is None:
            raise ApiVirhe(404, "Tuntematon reitti")
        return v(**params) if callable(v) else v

    def lataa(self, polku, **params):
        v = self.vastaukset.get(("lataa", polku), b"")
        return v

    def sulje(self):
        pass
