"""Hypothetical portfolios and synthetic quote data."""

import pytest

from backend.scenarios import Exposure, Portfolio, diversify, stress


@pytest.mark.parametrize("hedge,change", [(0, -100), (50, -50), (100, 0)])
def test_exposure(hedge, change):
    case = Exposure(code="USA", revenue=2200, costs=1100, exposed=50, hedge=hedge, appreciation=10)
    assert stress(case, {}) is None
    result = stress(case, {"USA": {"fx": {"2025-01-01": 1.1}}})
    assert result.stressed == pytest.approx(1)
    assert result.revenue_change == pytest.approx(change)
    assert result.net_change == pytest.approx(change / 2)


def test_hhi_and_shock():
    p = Portfolio(current={"USA": 100}, proposed={"USA": 50, "JPN": 50}, shocks={"USA": -10})
    r = diversify(p, {"USA": {"growth": {"2020": 4}}})
    assert r.hhi_change == -5000
    assert r.current.growth == 4 and r.proposed.growth is None
    assert r.proposed.shock == -5


@pytest.mark.parametrize(
    "bad", [{}, {"ZZZ": 100}, {"USA": 99}, {"USA": 101, "GBR": -1}, {"USA": float("nan")}]
)
def test_invalid(bad):
    with pytest.raises(ValueError):
        Portfolio(current=bad, proposed={"USA": 100})
