import os
import time
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend import schemas
from backend.analytics import DEFAULT, overview, profile, risk
from backend.catalog import MARKETS, METRICS, SOURCES, source_for
from backend.database import Base, Batch, engine, log, persist, series
from backend.reports import report


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        empty = session.scalar(select(Batch)) is None
    if empty and os.getenv("AUTO_SEED", "true").lower() == "true":
        from pipelines.ingest import read_snapshot

        persist(read_snapshot(), engine)
        log("snapshot_loaded")
    yield


app = FastAPI(
    title="ExportIQ",
    version="1.0.0",
    lifespan=lifespan,
    description="Canadian merchandise trade in CAD millions. Scores are illustrative analytical indicators, not validated financial risk ratings.",
)


@app.middleware("http")
async def timing(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    log(
        "request",
        method=request.method,
        route=getattr(request.scope.get("route"), "path", "unknown"),
        status=response.status_code,
        ms=round(1000 * (time.monotonic() - start)),
    )
    return response


def get_db():
    with Session(engine) as session:
        yield session


DB = Annotated[Session, Depends(get_db)]
Weight = Annotated[float, Query(ge=0, le=100, allow_inf_nan=False)]


def validate(code):
    if code not in MARKETS:
        raise HTTPException(404, "Unknown market. Use a listed ISO 3166 alpha-3 code.")
    return code


def require(data, code):
    if code not in data:
        raise HTTPException(503, "Market data unavailable. Run the ingestion pipeline.")
    return data[code]


@app.get("/api/health", response_model=schemas.Health)
def health(db: DB):
    """Check connectivity independently of data availability."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "loaded": db.scalar(select(Batch)) is not None}


@app.get("/api/overview", response_model=schemas.Overview)
def dashboard(
    db: DB,
    period: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
):
    """Choose a trade month. Macro and FX indicators always use latest available observations."""
    data = series(db)
    if "ALL" not in data:
        return {"timeline": [], "markets": []}
    timeline = overview(data)
    if not timeline:
        return {"timeline": [], "markets": []}
    period = period or timeline[-1]["period"]
    if not any(row["period"] == period for row in timeline):
        raise HTTPException(404, "Trade period unavailable")
    return dict(
        timeline=timeline,
        period=period,
        markets=[profile(c, data.get(c, {}), period) for c in MARKETS],
    )


@app.get("/api/countries", response_model=schemas.Countries)
def countries(
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    items = [dict(code=c, name=n, currency=cur, flag=f) for c, (n, cur, f) in MARKETS.items()]
    return dict(total=len(items), items=items[offset : offset + limit])


@app.get("/api/countries/{code}", response_model=schemas.Profile)
def country(code: str, db: DB):
    """Latest indicators and evidence periods. FX is CAD per foreign unit."""
    return profile(code, require(series(db, [validate(code)]), code))


@app.get("/api/countries/{code}/history", response_model=dict[str, list[schemas.Observation]])
def history(
    code: str,
    db: DB,
    metric: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 500,
):
    """Ascending annual, monthly or daily series. Limit applies to each metric."""
    if metric and metric not in METRICS:
        raise HTTPException(422, "Choose one of " + ", ".join(METRICS))
    data = require(series(db, [validate(code)]), code)
    return {
        k: [dict(period=t, value=v) for t, v in list(data.get(k, {}).items())[-limit:]]
        for k in ([metric] if metric else METRICS)
    }


@app.get("/api/compare", response_model=list[schemas.Profile])
def compare(db: DB, codes: Annotated[str, Query(pattern=r"^[A-Z]{3}(,[A-Z]{3}){1,5}$")]):
    """Compare two to six distinct markets, e.g. USA,GBR."""
    markets = [validate(c) for c in codes.split(",")]
    if len(set(markets)) != len(markets):
        raise HTTPException(422, "Choose distinct markets")
    data = series(db, markets)
    return [profile(c, require(data, c)) for c in markets]


@app.get("/api/risk/{code}", response_model=schemas.Risk)
def breakdown(
    code: str,
    db: DB,
    growth: Weight = DEFAULT["growth"],
    inflation: Weight = DEFAULT["inflation"],
    volatility: Weight = DEFAULT["volatility"],
):
    """Reweight available components. Sensitivity shows change after adding ten weight units to one component."""
    p = country(code, db)
    weights = dict(growth=growth, inflation=inflation, volatility=volatility)
    if not sum(weights.values()):
        raise HTTPException(422, "At least one weight must be positive")
    result = risk(p, weights)
    sensitivity = {}
    for k in weights:
        alt = risk(p, weights | {k: weights[k] + 10})["score"]
        sensitivity[k] = (
            None if alt is None or result["score"] is None else round(alt - result["score"], 1)
        )
    return dict(
        **result,
        sensitivity=sensitivity,
        baseline=p["risk"],
        dates=p["dates"],
        disclaimer="Illustrative analytical indicator, not a validated financial risk rating.",
    )


@app.get("/api/reports/{code}", response_model=schemas.Report)
def intelligence(code: str, db: DB):
    """Generate a deterministic brief with numbered references to observed data."""
    return report(country(code, db))


@app.get("/api/freshness", response_model=list[schemas.Freshness])
def freshness(db: DB):
    """Latest observation and original UTC ingestion time for each source."""
    return [
        dict(
            source=b.source,
            ingested=b.ingested,
            latest=b.details["latest"],
            link=SOURCES[b.source],
        )
        for b in db.scalars(select(Batch).order_by(Batch.source))
    ]


@app.get("/api/quality", response_model=list[schemas.Quality])
def quality(db: DB):
    """Missing values count explicit gaps in supplied data, excluding entirely absent dates."""
    return [
        dict(
            source=b.source,
            **b.details,
            metrics=[m for m in METRICS if source_for(m) == b.source],
        )
        for b in db.scalars(select(Batch).order_by(Batch.source))
    ]
