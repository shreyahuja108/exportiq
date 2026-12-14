"""Strict adapters. Validate responses before replacing any persisted data."""

import io
import time
from contextvars import ContextVar
from datetime import UTC, date, datetime
from zipfile import ZipFile

import httpx
import pandas as pd
from pydantic import AwareDatetime, BaseModel, Field, FiniteFloat, model_validator

from backend.catalog import MARKETS, METRICS, TRADE, WORLD_BANK, source_for
from backend.database import log

STAT = "https://www150.statcan.gc.ca/n1/tbl/csv/12100011-eng.zip"
VALET = "https://www.bankofcanada.ca/valet/observations/group/FX_RATES_DAILY/json?recent=365"


retry_count = ContextVar("retry_count", default=0)


def fetch(client, url):
    for attempt in range(3):
        try:
            response = client.get(url)
            response.raise_for_status()
            return response
        except httpx.HTTPError as exc:
            if (
                isinstance(exc, httpx.HTTPStatusError)
                and exc.response.status_code < 500
                and exc.response.status_code != 429
            ):
                raise
            if attempt == 2:
                raise
            retry_count.set(retry_count.get() + 1)
            log("retry", url=url, attempt=attempt + 1)
            time.sleep(2**attempt)


class Point(BaseModel):
    market: str
    metric: str
    period: str
    value: FiniteFloat

    @model_validator(mode="after")
    def validate_point(self):
        if self.metric not in METRICS or (
            self.market not in MARKETS and not (self.market == "ALL" and self.metric in TRADE)
        ):
            raise ValueError("Unknown series")
        fmt = "%Y-%m" if self.metric in TRADE else "%Y-%m-%d" if self.metric == "fx" else "%Y"
        when = datetime.strptime(self.period, fmt)
        if when.strftime(fmt) != self.period:
            raise ValueError("Invalid period")
        if self.metric not in ("growth", "inflation") and self.value <= 0:
            if self.metric not in TRADE or self.value < 0:
                raise ValueError("Invalid amount")
        return self


class Bundle(BaseModel):
    source: str
    ingested: AwareDatetime
    urls: list[str] = Field(min_length=1)
    rows: list[Point] = Field(min_length=1)
    missing: int = Field(ge=0)
    duplicates: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_bundle(self):
        seen = set()
        for r in self.rows:
            if r.period > self.ingested.date().isoformat():
                raise ValueError("Period after retrieval")
            key = (r.metric, r.market, r.period)
            if key in seen or source_for(r.metric) != self.source:
                raise ValueError("Duplicate or incorrect source")
            seen.add(key)
        expected = {
            (metric, market)
            for metric in METRICS
            if source_for(metric) == self.source
            for market in [*MARKETS, *(["ALL"] if metric in TRADE else [])]
        }
        if {(r.metric, r.market) for r in self.rows} != expected:
            raise ValueError("Incomplete source coverage")
        return self


def normalize(records):
    unique = {}
    missing = duplicates = 0
    for market, metric, period, value in records:
        if value is None:
            missing += 1
            continue
        point = Point(market=market, metric=metric, period=period, value=value)
        key = (market, metric, period)
        if key in unique:
            if unique[key] != point:
                raise ValueError("Conflicting observations")
            duplicates += 1
        unique[key] = point
    return list(unique.values()), missing, duplicates


def bundle(source, urls, records):
    rows, missing, duplicates = normalize(records)
    return Bundle(
        source=source,
        ingested=datetime.now(UTC),
        urls=urls,
        rows=rows,
        missing=missing,
        duplicates=duplicates,
    )


def statcan(client):
    with ZipFile(io.BytesIO(fetch(client, STAT).content)) as archive:
        if archive.getinfo("12100011.csv").file_size > 100_000_000:
            raise ValueError("Unexpected CSV size")
        with archive.open("12100011.csv") as file:
            d = pd.read_csv(file, low_memory=False)
    partners = {v[0]: k for k, v in MARKETS.items()} | {"All countries": "ALL"}
    d = d[
        (d.GEO == "Canada")
        & (d.Basis == "Balance of payments")
        & (d["Seasonal adjustment"] == "Seasonally adjusted")
        & d.Trade.isin(["Import", "Export"])
        & d["Principal trading partners"].isin(partners)
        & (d.REF_DATE >= "2014-01")
    ]
    if not ((d.UOM == "Dollars") & (d.SCALAR_FACTOR == "millions")).all():
        raise ValueError("Unexpected trade units")
    return bundle(
        "Statistics Canada",
        [STAT],
        (
            (
                partners[name],
                trade.lower() + "s",
                period,
                None if pd.isna(value) else value,
            )
            for name, trade, period, value in d[
                ["Principal trading partners", "Trade", "REF_DATE", "VALUE"]
            ].itertuples(index=False, name=None)
        ),
    )


class Annual(BaseModel):
    countryiso3code: str
    date: str
    value: FiniteFloat | None
    indicator: dict[str, str]


def world_bank(client):
    records = []
    urls = []
    for metric, indicator in WORLD_BANK.items():
        url = f"https://api.worldbank.org/v2/country/{';'.join(MARKETS)}/indicator/{indicator}?format=json&date=2014:{date.today().year}&per_page=1000"
        urls.append(url)
        meta, rows = fetch(client, url).json()
        if meta["pages"] != 1 or len(rows) != meta["total"]:
            raise ValueError("Incomplete World Bank response")
        for raw in rows:
            item = Annual.model_validate(raw)
            if item.indicator["id"] != indicator:
                raise ValueError("Unexpected indicator")
            records.append((item.countryiso3code, metric, item.date, item.value))
    return bundle("World Bank", urls, records)


def valet(client):
    observations = fetch(client, VALET).json()["observations"]
    records = []
    for row in observations:
        for code, (_, currency, _) in MARKETS.items():
            key = f"FX{currency}CAD"
            if key in row:
                records.append((code, "fx", row["d"], row[key]["v"] or None))
            elif "FXUSDCAD" in row:
                records.append((code, "fx", row["d"], None))
    return bundle("Bank of Canada", [VALET], records)
