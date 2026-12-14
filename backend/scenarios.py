"""Hypothetical cash flows. No order entry, optimization or stored user portfolios."""

from math import isclose
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

from backend.analytics import profile
from backend.catalog import MARKETS

Percent = Annotated[FiniteFloat, Field(ge=0, le=100, strict=True)]
Amount = Annotated[FiniteFloat, Field(ge=0, le=1e12, strict=True)]
Shock = Annotated[FiniteFloat, Field(ge=-100, le=100, strict=True)]


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Exposure(Inputs):
    code: str
    revenue: Amount
    costs: Amount
    exposed: Percent
    hedge: Percent
    appreciation: Annotated[FiniteFloat, Field(ge=-50, le=50, strict=True)]

    @model_validator(mode="after")
    def market(self):
        if self.code not in MARKETS:
            raise ValueError("Unknown currency market")
        return self


class Impact(BaseModel):
    currency: str
    period: str
    quote: FiniteFloat
    stressed: FiniteFloat
    revenue_change: FiniteFloat
    cost_change: FiniteFloat
    net_change: FiniteFloat


def stress(case, data):
    rates = data.get(case.code, {}).get("fx", {})
    if not rates:
        return None
    t = max(rates)
    factor = 1 / (1 + case.appreciation / 100)
    shift = (factor - 1) * case.exposed / 100 * (1 - case.hedge / 100)

    def impact(amount):
        return amount * shift or 0.0  # Canonicalize signed zero for fully hedged flows.

    return Impact(
        currency=MARKETS[case.code][1],
        period=t,
        quote=rates[t],
        stressed=rates[t] * factor,
        revenue_change=impact(case.revenue),
        cost_change=impact(case.costs),
        net_change=impact(case.revenue - case.costs),
    )


class Portfolio(Inputs):
    current: dict[str, Percent]
    proposed: dict[str, Percent]
    shocks: dict[str, Shock] = Field(default_factory=dict)

    @model_validator(mode="after")
    def allocations(self):
        if (self.current.keys() | self.proposed.keys() | self.shocks.keys()) - MARKETS.keys():
            raise ValueError("Unknown market")
        if any(
            not isclose(sum(a.values()), 100, rel_tol=0, abs_tol=1e-7)
            for a in (self.current, self.proposed)
        ):
            raise ValueError("Each allocation must total 100%")
        return self


class Allocation(BaseModel):
    hhi: FiniteFloat
    largest: FiniteFloat
    shock: FiniteFloat
    risk: FiniteFloat | None
    growth: FiniteFloat | None
    yoy: FiniteFloat | None


class Comparison(BaseModel):
    current: Allocation
    proposed: Allocation
    hhi_change: FiniteFloat


def diversify(portfolio, data):
    profiles = {c: profile(c, data.get(c, {})) for c in MARKETS}

    def calculate(weights):
        def weighted(metric):
            values = [(v, profiles[k][metric]) for k, v in weights.items() if v]
            if any(x is None for _, x in values):
                return None
            return sum(v * x / 100 for v, x in values)

        return Allocation(
            hhi=sum(v * v for v in weights.values()),
            largest=max(weights.values()),
            shock=sum(v * portfolio.shocks.get(k, 0) / 100 for k, v in weights.items()),
            risk=weighted("risk"),
            growth=weighted("growth"),
            yoy=weighted("yoy"),
        )

    current = calculate(portfolio.current)
    proposed = calculate(portfolio.proposed)
    return Comparison(current=current, proposed=proposed, hhi_change=proposed.hhi - current.hhi)
