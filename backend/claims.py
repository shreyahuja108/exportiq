"""Rebuild each requested claim from the resolved dataset before rendering it."""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, FiniteFloat

from backend.analytics import change, latest, previous, volatility
from backend.catalog import MARKETS, source_for
from backend.database import log
from backend.scenarios import Exposure, Portfolio, diversify, stress

UNITS = {
    "exports": "CAD M",
    "imports": "CAD M",
    "growth": "%",
    "inflation": "%",
    "gdp": "USD",
    "population": "people",
    "volatility": "%",
    "yoy": "%",
    "import_yoy": "%",
}
BASE = {"yoy": "exports", "import_yoy": "imports", "volatility": "fx"}


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    kind: Literal["observed", "change", "volatility", "forecast", "anomaly", "scenario"]
    market: str
    indicator: str
    period: str
    value: FiniteFloat
    unit: str
    direction: str | None = None
    reference: str | None = None
    source: str
    evidence: tuple[str, ...]
    method: str
    version: str = "v3.0"
    vintage: str
    assumptions: str = ""
    limitations: str = ""
    model: str | None = None
    horizon: int | None = None
    origin: str | None = None
    inputs: dict[str, FiniteFloat] = {}
    details: dict = {}


@dataclass(frozen=True)
class Target:
    market: str
    key: str
    vintage: str
    period: str | None = None
    flow: str | None = None
    horizon: int = 6
    scenario: Exposure | Portfolio | None = None


def derive(t, data):
    code, key = t.market, t.key
    metric = t.flow or BASE.get(key, key)
    rows = data.get(code, {}).get(metric, {})
    period = t.period or latest(rows)

    def make(kind, value, unit, dates, method, **extra):
        ids = tuple(f"{code}/{metric}/{p}" for p in dates)
        return Claim(
            id=f"{code}/{key}/{metric}/{period}/{t.horizon if key == 'forecast' else 0}",
            kind=kind,
            market=code,
            indicator=metric,
            period=period,
            value=value,
            unit=unit,
            source=extra.pop("source", source_for(metric)),
            evidence=ids,
            inputs={p: rows[p] for p in dates}
            if kind in ("observed", "change", "volatility")
            else {},
            method=method,
            vintage=t.vintage,
            **extra,
        )

    if key == "scenario":
        case = t.scenario
        if isinstance(case, Exposure) and case.code == code and (r := stress(case, data)):
            metric, period = "fx", r.period
            return make(
                "scenario",
                r.net_change,
                "CAD",
                [period],
                "reciprocal FX",
                source="Scenario inputs and Bank of Canada",
                details=case.model_dump(),
                assumptions="Fixed flows and costless perfect hedge",
                limitations="Hypothetical",
            )
        if isinstance(case, Portfolio) and code == "Portfolio":
            metric, period = "hhi", "Hypothetical"
            result = diversify(case, data)
            return make(
                "scenario",
                result.hhi_change,
                "points",
                ["current", "proposed"],
                "sum squared shares",
                source="Scenario inputs",
                details=dict(
                    inputs=case.model_dump(),
                    before=result.current.shock,
                    after=result.proposed.shock,
                ),
                reference="current",
                assumptions="Fixed allocations",
                limitations="Concentration alone cannot establish loss",
            )
        return None
    if period not in rows:
        return None
    dates = sorted(p for p in rows if p <= period)
    if key in ("yoy", "import_yoy"):
        ref = previous(period)
        value = change(rows[period], rows.get(ref))
        if value is None:
            return None
        return make(
            "change",
            value,
            "%",
            [ref, period],
            "100*(value/base-1)",
            reference=ref,
            direction="up" if value > 0 else "down" if value < 0 else "flat",
        )
    if key == "volatility":
        value = volatility({d: rows[d] for d in dates[-61:]})
        if value is None:
            return None
        return make(
            "volatility",
            value,
            "%",
            dates[-61:],
            "sample SD of 60 log returns × √252",
            assumptions="252 trading days",
        )
    if key == "forecast":
        from backend.forecast import forecast

        try:
            f = forecast({d: rows[d] for d in dates}, t.horizon)
        except ValueError:
            return None
        origin = period
        last = f.predictions[-1]
        period = last.period
        return make(
            "forecast",
            last.value,
            "CAD M",
            dates,
            f.method,
            origin=origin,
            horizon=t.horizon,
            model=f.model,
            assumptions="Rolling validation MAE selection",
            limitations=f.disclaimer,
            details=dict(
                lower=last.lower,
                upper=last.upper,
                coverage=f.test_coverage,
                origins=f.test_origins,
                target=f.nominal_target,
                mae=next(s.test.mae for s in f.scores if s.model == f.model),
            ),
            source="ExportIQ model on Statistics Canada",
        )
    if key == "anomaly":
        from backend.anomalies import detect

        d = detect({p: rows[p] for p in dates})
        if not d.evaluated:
            return None
        last = next((r for r in reversed(d.history) if r.reasons), None)
        return make(
            "anomaly",
            d.flagged,
            "months",
            dates,
            "MAD 3.5 or isolation 0.65",
            details=dict(
                evaluated=d.evaluated,
                last=last.period if last else None,
                reasons=last.reasons if last else [],
            ),
            limitations="No labelled accuracy",
        )
    return make(
        "observed",
        rows[period],
        f"CAD per {MARKETS[code][1]}" if key == "fx" else UNITS[key],
        [period],
        "source observation",
    )


def verify(candidate, target, data):
    expected = derive(target, data)
    if expected is None or candidate != expected:
        log("claim_rejected", reason="source_or_method_mismatch")
        return None
    return expected


def checked(target, data):
    candidate = derive(target, data)
    return verify(candidate, target, data) if candidate else None
