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
                original_weight=weights[k],
                formula={"growth": "50 − 10g", "inflation": "10|i|", "volatility": "4v"}[k],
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
    import_month = period or latest(data.get("imports", {}))
    period = period or latest(exports)
    dates["trade"] = period
    values = {k: data.get(k, {}).get(t) for k, t in dates.items() if k != "trade"}
    values.update(
        exports=exports.get(period),
        imports=data.get("imports", {}).get(import_month),
        yoy=change(exports.get(period), exports.get(previous(period))) if period else None,
        volatility=volatility(data.get("fx", {})),
    )
    dates.update(exports=period, imports=import_month)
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
    if not total.get("exports") or not total.get("imports"):
        return []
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


def profiles(data, codes, mode="latest", period=None):
    """Common mode aligns the annual risk pair, each other metric and daily FX sample."""
    if mode == "latest":
        return [profile(c, data.get(c, {}), period) for c in codes]

    def shared(*metrics):
        return set.intersection(*(set(data.get(c, {}).get(k, {})) for c in codes for k in metrics))

    annual = shared("growth", "inflation")
    fx = shared("fx")
    if not annual or len(fx) < 61:
        raise ValueError(
            "Common comparison needs a shared growth and inflation year and 61 shared FX dates."
        )
    aligned = {k: shared(k) for k in ("gdp", "population", "exports", "imports")}
    aligned.update(growth=annual, inflation=annual, fx=fx)
    if period and any(period not in aligned[k] for k in ("exports", "imports")):
        raise ValueError("The selected trade month is incomplete across markets.")
    return [
        profile(c, {k: {t: data[c][k][t] for t in dates} for k, dates in aligned.items()}, period)
        for c in codes
    ]


def rankings(markets, weights):
    scenarios = {
        "Default": DEFAULT,
        "Custom": weights,
        "Growth": dict(growth=60, inflation=20, volatility=20),
        "Prices": dict(growth=20, inflation=60, volatility=20),
        "Currency": dict(growth=20, inflation=20, volatility=60),
    }
    results = []
    for name, assumptions in scenarios.items():
        rows = []
        for market in markets:
            parts = risk(market, assumptions)
            scores = {
                p["key"]: p["contribution"] for p in parts["parts"] if p["contribution"] is not None
            }
            rows.append(
                dict(
                    code=market["code"],
                    score=parts["score"],
                    dominant=[k for k, v in scores.items() if v == max(scores.values()) and v > 0],
                )
            )
        available = [r["score"] for r in rows if r["score"] is not None]
        for row in rows:
            value = row["score"]
            row.update(
                rank=None if value is None else 1 + sum(x > value for x in available),
                tie=available.count(value) > 1,
            )
        results.append(dict(name=name, weights=assumptions, rows=rows))
    for i, base in enumerate(results[0]["rows"]):
        rivals = [r["rows"][i] for r in results]
        ranks = [r["rank"] for r in rivals if r["rank"] is not None]
        for r in rivals:
            r.update(
                rank_range=[min(ranks), max(ranks)] if ranks else None,
                rank_change=base["rank"] - r["rank"] if r["rank"] and base["rank"] else None,
                score_change=round(r["score"] - base["score"], 1)
                if r["rank"] and base["rank"]
                else None,
            )
    return results
