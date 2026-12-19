from PySide6.QtCore import QSettings

from savupaneeli import asetukset as A


def test_asetusten_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "_qsettings", lambda: QSettings(str(tmp_path / "a.ini"), QSettings.IniFormat))
    oletus = A.lue_asetukset()
    assert oletus.teema == "pinkki"
    assert oletus.osakkeet == ["BTC-USD", "ETH-USD"]
    a = A.Asetukset(paikkakunta="Tampere", pysakki="Hervanta", linja="3", osakkeet=["NOKIA.HE"], guild="1", teema="moderni")
    A.tallenna_asetukset(a)
    assert A.lue_asetukset() == a
