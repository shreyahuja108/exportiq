"""Pure functions. All trade amounts are in millions of Canadian dollars."""

from itertools import pairwise
from math import log, sqrt
from statistics import stdev

from backend.catalog import MARKETS, WORLD_BANK

DEFAULT = {"growth": 30, "inflation": 35, "volatility": 35}


def change(value, base):
    if value is None or not base:
        return None
    return (value / base - 1) * 100


def previous(period):
    return str(int(period[:4]) - 1) + period[4:]


def volatility(rates):
    prices = [rates[d] for d in sorted(rates)[-61:]]
    if len(prices) < 61:
        return None
    return stdev(log(b / a) for a, b in pairwise(prices)) * sqrt(252) * 100


def clamp(value):
    return max(0, min(100, value))


def risk(values, weights=None):
    weights = DEFAULT if weights is None else weights
    if sum(weights.values()) <= 0 or min(weights.values()) < 0:
        raise ValueError("Provide at least one positive weight and no negative weights")
    transforms = {
        "growth": lambda v: 50 - 10 * v,
        "inflation": lambda v: 10 * abs(v),
        "volatility": lambda v: 4 * v,
    }
    parts = {
        k: clamp(fn(values[k])) if values.get(k) is not None else None
        for k, fn in transforms.items()
    }
    active = sum(weights[k] for k, v in parts.items() if v is not None)
    breakdown = []
    for k, value in parts.items():
        share = weights[k] / active if value is not None and active else 0
        breakdown.append(
            dict(
                key=k,
                raw=values.get(k),
                score=value,
                weight=share,
                contribution=value * share if value is not None else None,
            )
        )
    score = round(sum(p["contribution"] or 0 for p in breakdown), 1) if active else None
    return dict(score=score, parts=breakdown)


def opportunity(values):
    growth, yoy = values.get("growth"), values.get("yoy")
    if growth is None or yoy is None:
        return None
    return round((clamp(50 + 10 * growth) + clamp(50 + 2 * yoy)) / 2, 1)


def latest(series):
    return max(series, default=None)


def profile(code, data, period=None):
    name, currency, flag = MARKETS[code]
    dates = {k: latest(data.get(k, {})) for k in [*WORLD_BANK, "fx"]}
    exports = data.get("exports", {})
    period = period or latest(exports)
    dates["trade"] = period
    values = {k: data.get(k, {}).get(t) for k, t in dates.items() if k != "trade"}
    values.update(
        exports=exports.get(period),
        imports=data.get("imports", {}).get(period),
        yoy=change(exports.get(period), exports.get(previous(period))) if period else None,
        volatility=volatility(data.get("fx", {})),
    )
    return dict(
        code=code,
        name=name,
        currency=currency,
        flag=flag,
        dates=dates,
        **values,
        risk=risk(values)["score"],
        opportunity=opportunity(values),
    )


def overview(data):
    total = data["ALL"]
    timeline = []
    for t in sorted(total["exports"].keys() & total["imports"].keys()):
        exports = total["exports"][t]
        imports = total["imports"][t]
        amounts = [data.get(c, {}).get("exports", {}).get(t) for c in MARKETS]
        complete = all(n is not None for n in amounts) and sum(amounts) > 0
        timeline.append(
            dict(
                period=t,
                exports=exports,
                imports=imports,
                balance=exports - imports,
                trade=exports + imports,
                hhi=round(sum((n / sum(amounts)) ** 2 for n in amounts) * 10000)
                if complete
                else None,
            )
        )
    return timeline
