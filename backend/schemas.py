"""Response contracts shared by runtime validation and the OpenAPI explorer."""

import re

from pydantic import BaseModel, Field, FiniteFloat, model_validator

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
    period: str | None = None
    timeline: list[MonthlyTrade]
    markets: list[Profile]


class Observation(BaseModel):
    period: str
    value: FiniteFloat


class Component(BaseModel):
    key: str
    raw: Number
    score: Number
    weight: float
    contribution: Number


class Risk(BaseModel):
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
        return self


class Freshness(BaseModel):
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
