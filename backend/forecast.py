"""Expanding-window experiments on consecutive, monthly trade observations."""

from functools import lru_cache

import numpy as np
from pydantic import BaseModel, FiniteFloat

from backend.schemas import Observation

HORIZONS = (3, 6, 12)
VALIDATION = 24
HOLDOUT = 12
MIN_TRAIN = 48
MODELS = ("Seasonal naive", "Exponential smoothing", "Seasonal ARIMA", "Lag ridge")


class Metrics(BaseModel):
    mae: FiniteFloat
    rmse: FiniteFloat
    mape: FiniteFloat | None


class Evaluation(BaseModel):
    model: str
    validation: Metrics
    test: Metrics


class Prediction(Observation):
    lower: FiniteFloat
    upper: FiniteFloat


class Forecast(BaseModel):
    vintage: str | None = None
    market: str | None = None
    flow: str | None = None
    model: str
    horizon: int
    as_of: str
    validation_origins: int
    test_start: str
    test_origins: int
    test_coverage: FiniteFloat
    history: list[Observation]
    predictions: list[Prediction]
    scores: list[Evaluation]
    nominal_target: int = 90
    method: str = "v2-expanding"
    disclaimer: str


def month(period, offset):
    year, m = map(int, period.split("-"))
    year, m = divmod(year * 12 + m - 1 + offset, 12)
    return f"{year:04}-{m + 1:02}"


def smooth(x, h):
    # Tune the smoothing coefficient only against one-step errors within this prefix.
    alpha = np.arange(1, 11) / 10
    levels = np.full_like(alpha, x[0])
    errors = np.zeros_like(alpha)
    for y in x[1:]:
        errors += (y - levels) ** 2
        levels += alpha * (y - levels)
    return np.repeat(levels[errors.argmin()], h)


def seasonal_arima(x, h):
    # SARIMA (1,0,0)(0,1,0)[12] with intercept, conditional least squares.
    diffs = x[12:] - x[:-12]
    a, b = diffs[:-1], diffs[1:]
    centered = a - a.mean()
    phi = np.clip((centered @ b) / max(centered @ centered, 1e-12), -0.98, 0.98)
    intercept = b.mean() - phi * a.mean()
    delta = diffs[-1]
    result = []
    for last_year in x[-12:][:h]:
        delta = intercept + phi * delta
        result.append(last_year + delta)
    return np.maximum(0, result)


def ridge(x, h):
    # Standardize within each origin. Recursive forecasts never read held-out lags.
    lags = np.array([1, 2, 3, 6, 12])
    design = x[np.arange(12, len(x))[:, None] - lags]
    mean, scale = design.mean(axis=0), design.std(axis=0)
    scale[scale == 0] = 1
    z = (design - mean) / scale
    y = x[12:]
    beta = np.linalg.solve(z.T @ z + 10 * np.eye(len(lags)), z.T @ (y - y.mean()))
    path = np.empty(len(x) + h)
    path[: len(x)] = x
    for i in range(len(x), len(path)):
        path[i] = max(0, y.mean() + ((path[i - lags] - mean) / scale) @ beta)
    return path[-h:]


def predict(train, h):
    return np.array([train[-12:][:h], smooth(train, h), seasonal_arima(train, h), ridge(train, h)])


def metrics(actual, errors):
    return Metrics(
        mae=np.abs(errors).mean(),
        rmse=np.sqrt(np.mean(errors**2)),
        mape=100 * np.abs(errors / actual).mean() if np.all(actual > 0) else None,
    )


def backtest(x, origins, h):
    actual = np.array([x[t : t + h] for t in origins])
    estimates = np.stack([predict(x[:t], h) for t in origins])
    errors = estimates - actual[:, None, :]
    return [metrics(actual, e) for e in errors.transpose(1, 0, 2)], errors


def forecast(values, h):
    return evaluate(tuple(sorted(values.items())), h)


@lru_cache(maxsize=96)
def evaluate(items, h):
    if h not in HORIZONS:
        raise ValueError("Choose 3, 6 or 12 months.")
    split = len(items) - HOLDOUT
    first = split - h - VALIDATION + 1
    if first < MIN_TRAIN:
        raise ValueError("Insufficient training and evaluation history.")
    periods, values = zip(*items, strict=True)
    x = np.asarray(values, dtype=float)
    if not np.isfinite(x).all() or any(month(periods[0], i) != t for i, t in enumerate(periods)):
        raise ValueError("Forecast requires an uninterrupted monthly history.")
    validation, errors = backtest(x, range(first, split - h + 1), h)
    winner = min(range(len(MODELS)), key=lambda i: validation[i].mae)
    radius = np.quantile(abs(errors[:, winner, :]), 0.9, axis=0, method="higher")
    tests = range(split, len(x) - h + 1)
    test, test_errors = backtest(x, tests, h)
    path = predict(x, h)[winner]
    return Forecast(
        model=MODELS[winner],
        horizon=h,
        as_of=periods[-1],
        validation_origins=VALIDATION,
        test_start=periods[split],
        test_origins=len(tests),
        test_coverage=100 * np.mean(abs(test_errors[:, winner, :]) <= radius),
        history=[Observation(period=t, value=y) for t, y in items[-24:]],
        predictions=[
            Prediction(period=month(periods[-1], i + 1), value=y, lower=max(0, y - r), upper=y + r)
            for i, (y, r) in enumerate(zip(path, radius, strict=True))
        ],
        scores=[
            Evaluation(model=name, validation=validation[i], test=test[i])
            for i, name in enumerate(MODELS)
        ],
        disclaimer="Experimental historical error bands. Selection reuses calibration data. Future coverage is not guaranteed. No financial advice or validated commercial predictions.",
    )
