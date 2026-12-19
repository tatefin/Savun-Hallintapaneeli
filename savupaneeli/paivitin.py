"""Ajastetut taustahaut: jokainen avain haetaan omalla välillään QThreadPoolissa, UI ei jäädy."""
from __future__ import annotations

import time
import weakref
from dataclasses import dataclass
from typing import Any, Callable

import shiboken6
from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal

from .asiakas import ApiVirhe, AvainVirhe, YhteysVirhe
from .kieli import _


class _Silta(QObject):
    """Sovelluksen elinajan elävä välittäjä taustasäikeiltä pääsäikeeseen.

    Työt eivät emitoi suoraan Paivittimen/Taustahaun signaalia: jos vastaanottaja tuhotaan kesken haun
    (esim. etusivulta poistettu upotettu näkymä), säie emitoisi tuhotun olion signaalia ja sovellus voisi
    kaatua. Välittäjä elää aina; vastaanottajaan pidetään vain heikkoa viitettä ja sen olemassaolo
    tarkistetaan pääsäikeessä ennen toimitusta."""
    tulos = Signal(object, tuple)

    def __init__(self):
        super().__init__()
        self.tulos.connect(self._toimita)

    @staticmethod
    def _toimita(kohde: weakref.ref, args: tuple) -> None:
        olio = kohde()
        if olio is not None and shiboken6.isValid(olio):
            olio._kasittele(*args)


_SILTA: _Silta | None = None
_POOL: QThreadPool | None = None


def _silta() -> _Silta:
    global _SILTA
    if _SILTA is None:
        _SILTA = _Silta()
    return _SILTA


def _pool() -> QThreadPool:
    """Yhteinen säiepooli: vastaanottajan tuhoaminen ei jää odottamaan käynnissä olevaa hakua (poolin purkaja odottaisi)."""
    global _POOL
    if _POOL is None:
        _POOL = QThreadPool()
        _POOL.setMaxThreadCount(8)
    return _POOL


@dataclass
class _Rekisteroity:
    polku: str
    params_fn: Callable[[], dict]
    vali_s: float
    ajastin: QTimer | None = None


class _Tyo(QRunnable):
    def __init__(self, paivitin: "Paivitin", avain: str, polku: str, params: dict):
        super().__init__()
        self.kohde, self.asiakas = weakref.ref(paivitin), paivitin.asiakas
        self.silta = _silta()
        self.avain, self.polku, self.params = avain, polku, params

    def _emit(self, *args) -> None:
        self.silta.tulos.emit(self.kohde, args)

    def run(self) -> None:
        try:
            data = self.asiakas.hae(self.polku, **self.params)
            self._emit(self.avain, True, data, "", "")
        except AvainVirhe as e:
            self._emit(self.avain, False, None, "avain", str(e))
        except YhteysVirhe as e:
            self._emit(self.avain, False, None, "yhteys", str(e))
        except ApiVirhe as e:
            self._emit(self.avain, False, None, "api", e.viesti)
        except Exception as e:  # noqa: BLE001 — mikään haku ei saa kaataa sovellusta
            self._emit(self.avain, False, None, "api", _("Odottamaton virhe: {virhe}").format(virhe=e))


class Paivitin(QObject):
    valmis = Signal(str, object)              # avain, data
    virhe = Signal(str, str, str)             # avain, viesti, tyyppi ("yhteys" | "avain" | "api")
    yhteys_muuttui = Signal(bool, object)     # ok, viimeksi onnistunut (epoch) tai None
    haku_paattyi = Signal(str)                # avain — aina lopuksi, onnistui tai ei
    def __init__(self, asiakas: Any, parent: QObject | None = None):
        super().__init__(parent)
        self.asiakas = asiakas
        self.pool = _pool()
        self.viimeisin: dict[str, Any] = {}
        self.viimeksi_ok: float | None = None
        self._rek: dict[str, _Rekisteroity] = {}
        self._kaynnissa: set[str] = set()
        self._yhteys_ok: bool | None = None
        self._avainvirhe_ilmoitettu = False
        self._kaynnistetty = False
        self._uudelleen: set[str] = set()
        self._kaynnissa_params: dict[str, dict] = {}

    def rekisteroi(self, avain: str, polku: str, params_fn: Callable[[], dict], vali_s: float) -> None:
        self._rek[avain] = _Rekisteroity(polku, params_fn, vali_s)

    def poista(self, avain: str) -> None:
        r = self._rek.pop(avain, None)
        self._uudelleen.discard(avain)
        if r and r.ajastin:
            r.ajastin.stop()

    @property
    def kaynnissa(self) -> bool:
        return self._kaynnistetty

    def _ajasta(self, avain: str) -> None:
        r = self._rek[avain]
        if r.ajastin is None:
            r.ajastin = QTimer(self)
            r.ajastin.timeout.connect(lambda a=avain: self.paivita_nyt(a))
        r.ajastin.start(int(r.vali_s * 1000))

    def kaynnista(self) -> None:
        self._kaynnistetty = True
        for avain in self._rek:
            self._ajasta(avain)
        self.paivita_nyt()

    def aloita(self, avain: str) -> None:
        """Käynnistää yhden (myöhemmin rekisteröidyn) avaimen ajastimen ja hakee sen heti, muita koskematta."""
        if avain in self._rek:
            self._ajasta(avain)
            self.paivita_nyt(avain)

    def paivita_nyt(self, avain: str | None = None) -> None:
        for a in ([avain] if avain else list(self._rek)):
            r = self._rek.get(a)
            if r is None:
                continue
            params = r.params_fn()
            if a in self._kaynnissa:
                if params != self._kaynnissa_params.get(a):
                    self._uudelleen.add(a)  # ruudun asetukset muuttuivat kesken haun: haetaan uudelleen heti perään
                continue
            self._kaynnissa.add(a)
            self._kaynnissa_params[a] = params
            self.pool.start(_Tyo(self, a, r.polku, params))

    def vaihda_asiakas(self, asiakas: Any) -> None:
        self.asiakas = asiakas
        self._avainvirhe_ilmoitettu = False

    def pysayta(self) -> None:
        self._kaynnistetty = False
        for r in self._rek.values():
            if r.ajastin:
                r.ajastin.stop()
        self.pool.clear()
        self.pool.waitForDone(1000)

    def _aseta_yhteys(self, ok: bool) -> None:
        if ok != self._yhteys_ok:
            self._yhteys_ok = ok
            self.yhteys_muuttui.emit(ok, self.viimeksi_ok)

    def _kasittele(self, avain: str, ok: bool, data: Any, tyyppi: str, viesti: str) -> None:
        self._kaynnissa.discard(avain)
        if ok:
            self.viimeisin[avain] = data
            self.viimeksi_ok = time.time()
            self._avainvirhe_ilmoitettu = False
            self._aseta_yhteys(True)
            self.valmis.emit(avain, data)
        elif tyyppi == "avain":
            if not self._avainvirhe_ilmoitettu:
                self._avainvirhe_ilmoitettu = True
                self.virhe.emit(avain, viesti, tyyppi)
        else:
            if tyyppi == "yhteys":
                self._aseta_yhteys(False)
            else:
                self._aseta_yhteys(True)
            self.virhe.emit(avain, viesti, tyyppi)
        self.haku_paattyi.emit(avain)
        if avain in self._uudelleen:
            self._uudelleen.discard(avain)
            self.paivita_nyt(avain)


class _KertaTyo(QRunnable):
    def __init__(self, haku: "Taustahaku", tunniste: int, polku: str, params: dict, lataa: bool):
        super().__init__()
        self.kohde, self.asiakas, self.silta = weakref.ref(haku), haku.asiakas, _silta()
        self.tunniste, self.polku, self.params, self.lataa = tunniste, polku, params, lataa

    def run(self) -> None:
        emit = lambda *a: self.silta.tulos.emit(self.kohde, a)  # noqa: E731
        try:
            f = self.asiakas.lataa if self.lataa else self.asiakas.hae
            emit(self.tunniste, True, f(self.polku, **self.params))
        except (ApiVirhe, AvainVirhe, YhteysVirhe) as e:
            viesti = e.viesti if isinstance(e, ApiVirhe) else (_("Ei yhteyttä savuun") if isinstance(e, YhteysVirhe) else str(e))
            emit(self.tunniste, False, viesti)
        except Exception as e:  # noqa: BLE001
            emit(self.tunniste, False, _("Odottamaton virhe: {virhe}").format(virhe=e))


class Taustahaku(QObject):
    """Kertahaut näkymille (haku-, päivitä- ja latausnapit) ilman että UI jäätyy."""
    def __init__(self, asiakas: Any, parent: QObject | None = None):
        super().__init__(parent)
        self.asiakas = asiakas
        self.pool = _pool()
        self._kasittelijat: dict[int, tuple[Callable, Callable]] = {}
        self._seuraava = 0

    def hae(self, polku: str, params: dict, valmis: Callable[[Any], None], virhe: Callable[[str], None], lataa: bool = False) -> None:
        self._seuraava += 1
        self._kasittelijat[self._seuraava] = (valmis, virhe)
        self.pool.start(_KertaTyo(self, self._seuraava, polku, {k: v for k, v in params.items() if v not in (None, "")}, lataa))

    def _kasittele(self, tunniste: int, ok: bool, data: Any) -> None:
        valmis, virhe = self._kasittelijat.pop(tunniste, (None, None))
        if valmis is None:
            return
        (valmis if ok else virhe)(data)
