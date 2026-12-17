"""Response contracts shared by runtime validation and the OpenAPI explorer."""

import re

from pydantic import BaseModel, Field, FiniteFloat, model_validator

from backend.claims import Claim, Target, derive

Number = FiniteFloat | None


class Health(BaseModel):
    status: str
    loaded: bool


class Country(BaseModel):
    code: str
    name: str
    currency: str
    flag: str


class Countries(BaseModel):
    total: int
    items: list[Country]


class Profile(Country):
    dates: dict[str, str | None]
    exports: Number = Field(description="Monthly merchandise exports, CAD millions")
    imports: Number = Field(description="Monthly merchandise imports, CAD millions")
    yoy: Number = Field(description="Monthly exports vs same month last year, percent")
    growth: Number = Field(description="Real GDP growth, annual percent")
    inflation: Number = Field(description="Consumer price inflation, annual percent")
    gdp: Number = Field(description="Current US dollars")
    population: Number
    fx: Number = Field(description="CAD per unit of foreign currency")
    volatility: Number = Field(
        description="Annualized standard deviation of 60 log returns, percent"
    )
    risk: Number = Field(description="Illustrative weighted indicator, 0–100")
    opportunity: Number = Field(description="Illustrative growth composite, 0–100")


class MonthlyTrade(BaseModel):
    period: str
    exports: float
    imports: float
    trade: float
    balance: float
    hhi: int | None = Field(description="0–10,000, within tracked markets only")


class Overview(BaseModel):
    vintage: str | None = None
    period: str | None = None
    timeline: list[MonthlyTrade]
    markets: list[Profile]


class Observation(BaseModel):
    period: str
    value: FiniteFloat


class Component(BaseModel):
    original_weight: float
    formula: str
    key: str
    raw: Number
    score: Number
    weight: float
    contribution: Number


class ScenarioRank(BaseModel):
    code: str
    score: Number
    dominant: list[str]
    rank: int | None
    tie: bool
    rank_range: list[int] | None
    rank_change: int | None
    score_change: Number


class Ranking(BaseModel):
    name: str
    weights: dict[str, float]
    rows: list[ScenarioRank]


class Risk(BaseModel):
    mode: str
    method: str
    vintage: str
    scenarios: list[Ranking]
    warnings: list[str]
    score: Number
    baseline: Number
    parts: list[Component]
    sensitivity: dict[str, Number]
    dates: dict[str, str | None]
    disclaimer: str


class Evidence(Observation):
    source: str
    label: str
    unit: str


class Report(BaseModel):
    claims: list[Claim] = []
    vintage: str | None = None
    method: str | None = None
    parameters: dict = {}
    name: str
    sections: dict[str, str]
    evidence: list[Evidence]

    @model_validator(mode="after")
    def verify_citations(self):
        required = {"Market overview", "Opportunity signals", "Risk factors", "Limitations"}
        if set(self.sections) != required or not all(self.sections.values()):
            raise ValueError("Incomplete brief")
        cited = {
            int(ref) for text in self.sections.values() for ref in re.findall(r"\[(\d+)\]", text)
        }
        if cited != set(range(1, len(self.evidence) + 1)):
            raise ValueError("Citations must match the evidence list")
        from backend.catalog import MARKETS
        from backend.reports import canonical

        expected = canonical(self.name, self.evidence)
        if expected["sections"] != self.sections or expected["evidence"] != [
            e.model_dump() for e in self.evidence
        ]:
            raise ValueError("Unsupported report text or evidence")
        if self.method or self.claims:
            if len(self.claims) != len(self.evidence):
                raise ValueError("Unbound evidence")
            for c, e in zip(self.claims, self.evidence, strict=True):
                key = {
                    "Canadian exports": "exports",
                    "Export growth": "yoy",
                    "GDP growth": "growth",
                    "Inflation": "inflation",
                    "Annualized FX volatility": "volatility",
                }[e.label]
                target = Target(c.market, key, self.vintage, e.period)
                if (
                    self.method != "brief-v3"
                    or not self.vintage
                    or (
                        key in ("exports", "yoy")
                        and e.period != self.parameters.get("trade_period")
                    )
                    or c != derive(target, {c.market: {c.indicator: c.inputs}})
                    or c.vintage != self.vintage
                    or c.value != e.value
                    or c.period != e.period
                    or c.source != e.source
                    or c.market != self.parameters.get("market")
                    or MARKETS.get(c.market, [None])[0] != self.name
                ):
                    raise ValueError("Claim mismatch")
        return self


class Freshness(BaseModel):
    age: int
    observation_age: int
    stale: bool
    limit: int
    observation_limit: int
    earliest: str
    links: dict[str, str]
    source: str
    latest: str
    ingested: str
    link: str


class Quality(BaseModel):
    source: str
    latest: str
    count: int
    missing: int
    duplicates: int
    metrics: list[str]
    urls: list[str]


class Execution(BaseModel):
    id: str
    started: str
    mode: str
    status: str
    duration_ms: int | None
    vintage: str | None
    details: dict[str, dict]
    error: str | None


class Pipeline(BaseModel):
    runs: list[Execution]
    freshness: list[dict]
