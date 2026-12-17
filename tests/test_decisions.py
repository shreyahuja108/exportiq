import pytest

from backend.analytics import DEFAULT, profile, profiles, rankings, risk


def test_flow_dates_scaling_and_ties():
    p = profile("USA", dict(exports={"2024-01": 1}, imports={"2024-02": 2}))
    assert p["dates"]["imports"] == "2024-02" and p["imports"] == 2
    assert profile("USA", {"imports": {"2024-02": 2}}, "2024-01")["imports"] is None
    a = dict(code="USA", growth=2, inflation=2, volatility=5)
    assert risk(a)["score"] == risk(a, {k: v * 2 for k, v in DEFAULT.items()})["score"] == 23
    scenarios = rankings([a, a | dict(code="JPN"), a | dict(code="GBR", growth=5)], DEFAULT)
    rows = scenarios[0]["rows"]
    assert [r["rank"] for r in rows] == [1, 1, 3]
    assert rows[0]["tie"] and rows[0]["dominant"] == ["growth"]
    assert scenarios[-1]["rows"][0]["dominant"] == ["volatility"]


def test_mixed_and_common():
    data = {
        c: dict(
            fx={str(i): i + 1 for i in range(61)},
            growth={"2023": 2, "2024": 3},
            inflation={"2023": 5},
        )
        for c in ["USA", "JPN"]
    }
    data["JPN"]["inflation"]["2024"] = 1
    assert profiles(data, list(data), "latest")[1]["inflation"] == 1
    assert all(
        m["inflation"] == 5 and m["growth"] == 2 for m in profiles(data, list(data), "common")
    )
    data["USA"]["fx"].pop("1")
    with pytest.raises(ValueError, match="shared"):
        profiles(data, list(data), "common")
