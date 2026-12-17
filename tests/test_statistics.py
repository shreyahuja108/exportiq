"""Synthetic sequences isolate scaling, leakage and metric definitions."""

import pytest

from backend.forecast import month
from scripts.injections import fixture
from scripts.origins import experiment
from scripts.statistics_v3 import scores


def test_known_scores():
    r = dict(scale=2, scale2=4, observed=10, squared=9, absolute=3, lower=8, upper=12)
    other = r | dict(squared=1, absolute=1, observed=20)
    s = scores([r, other], 4)
    assert s["mae"] == 2 and s["mase"] == 1 and s["mape"] == 17.5
    assert s["rmse"] == pytest.approx(5**0.5)
    assert s["rmsse"] == pytest.approx((5 / 4) ** 0.5)
    assert s["coverage"] == 50 and s["relative_mae"] == 0.5 and s["width"] == 4
    zero = scores([r | dict(scale=0, scale2=0, observed=0)], 0)
    assert zero["mape"] is zero["rmsse"] is zero["mase"] is zero["relative_mae"] is None


@pytest.mark.parametrize("h", [3, 6, 12])
def test_prefix_and_separation(h):
    x = {month("2000-01", i): float(i) for i in range(154)}

    def run():
        return list(experiment(x, h, "v3-separated"))

    rows = run()
    blocks = [
        [r for r in rows if r["block"] == k] for k in ["selection", "calibration", "evaluation"]
    ]
    for a, b in zip(blocks[:2], blocks[1:], strict=True):
        assert max(r["target"] for r in a) < min(r["target"] for r in b)
        assert len({r["origin"] for r in a}) == 24
    assert all(r["scale"] == 12 and r["scale2"] == 144 for r in rows)
    x[list(x)[-12]] += 10000
    new = run()
    start = blocks[2][0]["origin"]
    for r, n in zip(rows, new, strict=True):
        assert r["selected"] == n["selected"]
        if r["origin"] <= start:
            for k in ("scale", "scale2", "predicted", "upper", "lower"):
                assert r[k] == n[k]


def test_common_eligibility():
    import pandas as pd

    d = pd.read_csv("docs/injections.csv")
    assert len(d) == 270 and d.seed.nunique() == 3
    assert (
        d.groupby(["seed", "sigma", "size", "window", "sign"], dropna=False)
        .eligible.nunique()
        .max()
        == 1
    )
    assert d.eligible.min() > 0
    assert fixture(7, 3, 8) == fixture(7, 3, 8)
