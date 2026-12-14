"""All hand-written numeric examples in this file are synthetic test fixtures."""

import math

import pytest

from backend.analytics import change, opportunity, overview, profile, risk, volatility
from backend.catalog import MARKETS
from backend.reports import report


def test_components_and_weights():
    result = risk(dict(growth=2, inflation=-2, volatility=5))
    assert result["score"] == 23
    assert [p["score"] for p in result["parts"]] == [30, 20, 20]
    assert sum(p["contribution"] for p in result["parts"]) == 23


def test_clamping_and_renormalization():
    result = risk(dict(growth=-12, inflation=0), dict(growth=1, inflation=1, volatility=2))
    assert result["score"] == 50
    assert [p["weight"] for p in result["parts"]] == [0.5, 0.5, 0]
    assert risk({})["score"] is None
    assert risk({"growth": 0}, dict(growth=0, inflation=2, volatility=2))["score"] is None
    with pytest.raises(ValueError):
        risk({}, dict(growth=0, inflation=0, volatility=0))


def test_fx_window_and_sample_deviation():
    prices = {i: 1 for i in range(60)}
    assert volatility(prices) is None
    prices[60] = math.e
    assert volatility(prices) == pytest.approx(math.sqrt(252 / 60) * 100)
    prices[-1] = 10
    assert volatility(prices) == pytest.approx(math.sqrt(252 / 60) * 100)


def test_missing_trade_and_opportunity():
    assert change(0, 1) == -100
    assert change(2, 0) is None
    assert change(None, 10) is None
    assert opportunity(dict(growth=10, yoy=-40)) == 50
    assert opportunity(dict(growth=10)) is None
    p = profile("USA", {"exports": {"2019-01": 2, "2021-01": 3}})
    assert p["yoy"] is None
    assert p["risk"] is None


def test_concentration():
    d = {c: {"exports": {"2020-01": 1}} for c in MARKETS}
    d["ALL"] = {"exports": {"2020-01": 25}, "imports": {"2020-01": 30}}
    row = overview(d)[0]
    assert row["balance"] == -5 and row["hhi"] == round(10000 / len(MARKETS))
    del d["USA"]
    assert overview(d)[0]["hhi"] is None


def test_report_missing_evidence():
    r = report(profile("JPN", {}))
    assert not r["evidence"]
    assert "Missing evidence" in r["sections"]["Limitations"]
    assert "[" not in str(r["sections"])


def test_report_partial_evidence():
    r = report(profile("JPN", {"inflation": {"2020": 1.2}}))
    assert len(r["evidence"]) == 1
    assert "1.20% [1]" in r["sections"]["Risk factors"]
    assert "2020" == r["evidence"][0]["period"]


def test_malformed_report_rejected():
    from backend.schemas import Report

    result = report(profile("JPN", {"inflation": {"2020": 1.2}}))
    Report.model_validate(result)
    result["sections"]["Risk factors"] = "Inflation [2]"
    with pytest.raises(ValueError, match="Citations"):
        Report.model_validate(result)
    result["sections"].pop("Limitations")
    with pytest.raises(ValueError, match="Incomplete"):
        Report.model_validate(result)
