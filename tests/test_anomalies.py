"""Synthetic series to test timing and explanations."""

from backend.anomalies import detect, diagnostics
from backend.forecast import month


def test_flat_seasonal_and_spike():
    d = {month("2015-01", i): 100 + i % 12 for i in range(60)}
    assert detect(d).flagged == 0
    d["2020-01"] = 200
    r = detect(d)
    assert r.flagged == 1 and "zero MAD" in r.history[-1].reasons[0]
    assert r.history[-1].z is None and r.history[-1].change == 100


def test_prior_only_and_threshold():
    d = {month("2015-01", i): 100 + i**2 % 19 for i in range(84)}
    d["2022-01"] = 1000
    a = detect(d, 1, 0.5)
    assert a.history[-1].isolation > 0.5 and a.history[-1].z > 3
    assert a.flagged > detect(d, 9, 1).flagged
    diagnostics.cache_clear()
    d["2022-02"] = 999999
    assert detect(d, 1, 0.5).history[:-1] == a.history


def test_no_calendar_compression():
    d = {"2023-01": 3, "2024-02": 5}
    r = detect(d)
    assert not r.evaluated and r.gaps == 12
    assert r.history[-1].change is None
