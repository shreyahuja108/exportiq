"""Synthetic monthly fixtures with known seasonal structure."""

import numpy as np
import pytest

from backend.forecast import backtest, forecast, metrics, month, predict


def history(n=120):
    return {month("2015-01", i): float(1 + i % 12) for i in range(n)}


@pytest.mark.parametrize("h", [3, 6, 12])
def test_selection_and_calendar(h):
    r = forecast(history(), h)
    assert r.model == "Seasonal naive"
    assert r.scores[0].test.mae == 0
    assert r.predictions[0].period == "2025-01"
    assert all(p.lower <= p.value <= p.upper for p in r.predictions)
    assert r.test_origins == 13 - h


def test_no_future_data():
    data = history()
    before = forecast(data, 6)
    for t in list(data)[-12:]:
        data[t] += 1000
    after = forecast(data, 6)
    assert before.model == after.model
    assert [s.validation for s in before.scores] == [s.validation for s in after.scores]
    assert after.scores[0].test.mae > 0
    x = np.arange(120, dtype=float)
    expected = predict(x[:80], 12)
    x[80:] = 1e4
    _, errors = backtest(x, [80], 12)
    np.testing.assert_allclose(errors[0] + x[80:92], expected)


def test_missing_or_short():
    with pytest.raises(ValueError, match="Insufficient"):
        forecast(history(30), 3)
    d = history()
    del d["2016-09"]
    with pytest.raises(ValueError, match="uninterrupted"):
        forecast(d, 3)


def test_metrics():
    s = metrics(np.array([0, 2]), np.array([1, -3]))
    assert s.mape is None and s.mae == 2 and s.rmse == pytest.approx(5**0.5)
    assert metrics(np.array([10]), np.array([-2])).mape == 20
