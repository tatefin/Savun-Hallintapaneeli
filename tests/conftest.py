import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest


@pytest.fixture(scope="session", autouse=True)
def _roskienkeruu_paasaikeessa(qapp):
    """Kuten sovelluksessa: syklinen GC vain pääsäikeessä, muuten taustahakujen säikeet voivat tuhota
    widgettejä ja testiajo jumittua (ks. savupaneeli/roskienkeruu.py)."""
    from savupaneeli.roskienkeruu import Roskienkeruu
    keraaja = Roskienkeruu(vali_ms=200)
    yield
    keraaja.lopeta()
