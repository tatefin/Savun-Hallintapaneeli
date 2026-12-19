"""Sovelluksen asetukset (QSettings) ja API-avain (järjestelmän avainnippu)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields

from PySide6.QtCore import QSettings

KEYRING_PALVELU = "savu-hallintapaneeli"
KEYRING_TUNNUS = "api-avain"


@dataclass
class Asetukset:
    palvelin: str = "https://savu.dy.fi/savu-api"
    paikkakunta: str = "Helsinki"
    pysakki: str = "Kamppi"
    linja: str = ""
    osakkeet: list[str] = field(default_factory=lambda: ["BTC-USD", "ETH-USD"])
    guild: str = ""
    teema: str = "pinkki"
    kieli: str = ""          # "" = järjestelmän kieli (fi/en/sv)
    webkamera: str = ""      # Savu-näkymän webkameralinkki; tyhjä = ei nappia


def _qsettings() -> QSettings:
    return QSettings("savu", "hallintapaneeli")


def lue_asetukset() -> Asetukset:
    s = _qsettings()
    oletus = Asetukset()
    arvot = {}
    for f in fields(Asetukset):
        arvo = s.value(f.name, None)
        if arvo is None:
            continue
        if f.name == "osakkeet":
            arvo = [a for a in (arvo if isinstance(arvo, list) else str(arvo).split(",")) if a]
        arvot[f.name] = arvo
    return Asetukset(**{**asdict(oletus), **arvot})


def tallenna_asetukset(a: Asetukset) -> None:
    s = _qsettings()
    for nimi, arvo in asdict(a).items():
        s.setValue(nimi, ",".join(arvo) if nimi == "osakkeet" else arvo)
    s.sync()


def lue_avain() -> str:
    try:
        import keyring
        return keyring.get_password(KEYRING_PALVELU, KEYRING_TUNNUS) or ""
    except Exception:
        return ""


def tallenna_avain(avain: str) -> None:
    import keyring
    keyring.set_password(KEYRING_PALVELU, KEYRING_TUNNUS, avain)
