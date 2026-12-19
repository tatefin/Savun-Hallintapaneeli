"""HTTP-asiakas Savun rajapintaan (savu/api.js)."""
from __future__ import annotations

from typing import Any

import httpx

from .kieli import _

AIKAKATKAISU_S = 25.0
YHTEYS_S = 5.0


class YhteysVirhe(Exception):
    """Savuun ei saatu yhteyttä (verkko, DNS, aikakatkaisu)."""


class AvainVirhe(Exception):
    """API-avain puuttuu tai on väärä (401)."""


class ApiVirhe(Exception):
    def __init__(self, status: int, viesti: str):
        super().__init__(f"{status}: {viesti}")
        self.status = status
        self.viesti = viesti


class SavuAsiakas:
    def __init__(self, perus_url: str, avain: str, transport: httpx.BaseTransport | None = None):
        self.perus_url = perus_url.rstrip("/")
        self.avain = avain
        self._http = httpx.Client(timeout=httpx.Timeout(AIKAKATKAISU_S, connect=YHTEYS_S), transport=transport, follow_redirects=True)

    def _pyynto(self, polku: str, params: dict[str, Any]) -> httpx.Response:
        params = {k: v for k, v in params.items() if v not in (None, "")}
        try:
            r = self._http.get(f"{self.perus_url}/api/v1/{polku.lstrip('/')}", params=params,
                               headers={"Authorization": f"Bearer {self.avain}"})
        except httpx.TransportError as e:
            raise YhteysVirhe(str(e)) from e
        if r.status_code == 401:
            raise AvainVirhe(_("API-avain puuttuu tai on väärä — tarkista asetukset"))
        if r.status_code != 200:
            try:
                viesti = r.json().get("virhe") or f"HTTP {r.status_code}"
            except ValueError:
                if r.status_code in (502, 503, 504):
                    # nginx vastaa, mutta botti (rajapinta) ei ole käynnissä
                    raise YhteysVirhe(_("Savun rajapinta ei vastaa (HTTP {koodi})").format(koodi=r.status_code))
                viesti = _("Palvelin vastasi virheellä (HTTP {koodi})").format(koodi=r.status_code)
            raise ApiVirhe(r.status_code, viesti)
        return r

    def hae(self, polku: str, **params: Any) -> Any:
        r = self._pyynto(polku, params)
        try:
            j = r.json()
        except ValueError as e:
            raise ApiVirhe(r.status_code, _("Palvelin palautti virheellisen vastauksen")) from e
        if not j.get("ok"):
            raise ApiVirhe(r.status_code, j.get("virhe") or _("Tuntematon virhe"))
        return j.get("data")

    def lataa(self, polku: str, **params: Any) -> bytes:
        return self._pyynto(polku, params).content

    def sulje(self) -> None:
        self._http.close()
