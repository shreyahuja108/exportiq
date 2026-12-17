import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend import schemas
from backend.analyst import Answer, Question, analyze, configured_provider
from backend.analytics import DEFAULT, overview, profile, profiles, rankings, risk
from backend.anomalies import Detection, detect
from backend.catalog import MARKETS, METRICS, SOURCES, TRADE, WORLD_BANK, source_for
from backend.coverage import problems
from backend.database import Active, Batch, Run, engine, log, series
from backend.forecast import Forecast, forecast
from backend.reports import verified_report
from backend.scenarios import Comparison, Exposure, Impact, Portfolio, diversify, stress
from backend.security import Guard
from backend.vintages import archived, batches, differences, select_archive


@asynccontextmanager
async def lifespan(app):
    if os.getenv("INIT_SCHEMA", "true").lower() == "true":
        from pipelines.bootstrap import initialize

        initialize(engine)
    yield


app = FastAPI(
    title="ExportIQ",
    version="3.0.0",
    lifespan=lifespan,
    description="Canadian merchandise trade in CAD millions. Scores are illustrative analytical indicators, not validated financial risk ratings.",
)


app.add_middleware(Guard)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    # Do not echo questions, scenario amounts or non-JSON floating-point values.
    return JSONResponse({"detail": [{"loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]}, 422)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    log("database_error", error=type(exc).__name__)
    return JSONResponse({"detail": "Database unavailable"}, 503)


Digest = Annotated[str, Query(pattern="^[0-9a-f]{64}$")]


def connection():
    with Session(engine) as session:
        if engine.dialect.name == "sqlite":
            session.execute(text("BEGIN"))
        else:
            session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        yield session


LiveDB = Annotated[Session, Depends(connection)]


def resolved(db: LiveDB, response: Response, vintage: Digest | None = None):
    if vintage and os.getenv("PUBLIC_DEMO", "false").lower() == "true":
        raise HTTPException(404, "Unavailable")
    if vintage:
        select_archive(db, vintage)
    else:
        db.info["vintage"] = db.scalar(select(Active.digest).where(Active.id == 1))
    response.headers["X-Data-Vintage"] = vintage_id(db)
    response.headers["X-Method-Version"] = "v3.0"
    return db


DB = Annotated[Session, Depends(resolved)]
Weight = Annotated[float, Query(ge=0, le=100, allow_inf_nan=False)]


def vintage_id(db):
    return db.info.get("vintage") or "unavailable"


@app.get("/api/vintages")
def vintages(db: LiveDB):
    """First recorded local activation, not publisher release time."""
    first = func.min(Run.started)
    rows = db.execute(
        select(Run.vintage, first)
        .where(Run.status == "success", Run.vintage.is_not(None))
        .group_by(Run.vintage)
        .order_by(first.desc())
    )
    return dict(
        active=db.scalar(select(Active.digest).where(Active.id == 1)),
        items=[dict(digest=d, first_run=t) for d, t in rows],
    )


@app.get("/api/revisions")
def revisions(db: LiveDB, before: Digest, after: Digest):
    return dict(
        before=before, after=after, **differences(archived(db, before), archived(db, after))
    )


def validate(code):
    if code not in MARKETS:
        raise HTTPException(404, "Unknown market. Use a listed ISO 3166 alpha-3 code.")
    return code


def require(data, code):
    if code not in data:
        raise HTTPException(503, "Market data unavailable. Run the ingestion pipeline.")
    return data[code]


@app.get("/api/health", response_model=schemas.Health)
def health(db: LiveDB):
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
        vintage=vintage_id(db),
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


Month = Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]


def comparable(db, codes, mode, period=None):
    data = series(db, codes)
    for c in codes:
        require(data, c)
    try:
        return profiles(data, codes, mode, period)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/compare", response_model=list[schemas.Profile])
def compare(
    db: DB,
    codes: Annotated[str, Query(pattern=r"^[A-Z]{3}(,[A-Z]{3}){1,5}$")],
    mode: Literal["common", "latest"] = "latest",
    period: Month = None,
):
    """Compare two to six distinct markets, e.g. USA,GBR."""
    markets = [validate(c) for c in codes.split(",")]
    if len(set(markets)) != len(markets):
        raise HTTPException(422, "Choose distinct markets")
    return comparable(db, markets, mode, period)


@app.get("/api/risk/{code}", response_model=schemas.Risk)
def breakdown(
    code: str,
    db: DB,
    mode: Literal["common", "latest"] = "latest",
    growth: Weight = DEFAULT["growth"],
    inflation: Weight = DEFAULT["inflation"],
    volatility: Weight = DEFAULT["volatility"],
):
    """Reweight available components. Sensitivity shows change after adding ten weight units to one component."""
    validate(code)
    markets = comparable(db, list(MARKETS), mode)
    p = next(m for m in markets if m["code"] == code)
    warnings = [
        "Annual macro and daily FX periods differ. Higher scores indicate higher illustrative risk."
    ]
    if (
        len({(m["dates"]["growth"], m["dates"]["inflation"], m["dates"]["fx"]) for m in markets})
        > 1
    ):
        warnings.append("Mixed observation dates across markets. Consider common periods.")
    if any(m[k] is None for m in markets for k in DEFAULT):
        warnings.append("Missing inputs redistribute weights. Ranks may not be comparable.")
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
        mode=mode,
        method="heuristic-v1",
        vintage=vintage_id(db),
        warnings=warnings,
        scenarios=rankings(markets, weights),
        sensitivity=sensitivity,
        baseline=p["risk"],
        dates=p["dates"],
        disclaimer="Illustrative analytical indicator, not a validated financial risk rating.",
    )


@app.get("/api/reports/{code}", response_model=schemas.Report)
def intelligence(code: str, db: DB, period: Month = None):
    """Generate a deterministic brief with numbered references to observed data."""
    data = series(db, [validate(code)])
    require(data, code)
    return verified_report(code, data, vintage_id(db), period)


@app.get("/api/freshness", response_model=list[schemas.Freshness])
def freshness(db: DB):
    """Latest observation and original UTC ingestion time for each source."""
    from calendar import monthrange
    from datetime import date

    from pipelines.sources import VALET

    now = datetime.now(UTC)
    data = series(db)
    results = []
    for b in batches(db):
        age = (now - datetime.fromisoformat(b.ingested)).days
        limit, obs_limit = {
            "Bank of Canada": (7, 10),
            "Statistics Canada": (45, 100),
            "World Bank": (365, 730),
        }[b.source]
        times = [
            t
            for values in data.values()
            for k, rows in values.items()
            if source_for(k) == b.source
            for t in rows
        ]
        if not times:
            continue
        latest = max(times)
        if len(latest) == 4:
            end = date(int(latest), 12, 31)
        elif len(latest) == 7:
            y, m = map(int, latest.split("-"))
            end = date(y, m, monthrange(y, m)[1])
        else:
            end = date.fromisoformat(latest)
        obs_age = (now.date() - end).days
        links = {}
        if b.source == "World Bank":
            links = {
                indicator: "https://data.worldbank.org/indicator/" + indicator
                for indicator in WORLD_BANK.values()
            }
        elif b.source == "Bank of Canada":
            links = {f"FX{currency}CAD": VALET for _, currency, _ in MARKETS.values()}
        else:
            links = {f"12-10-0011-01 {k}": SOURCES[b.source] for k in TRADE}
        results.append(
            dict(
                source=b.source,
                ingested=b.ingested,
                latest=latest,
                earliest=min(times),
                link=SOURCES[b.source],
                age=age,
                limit=limit,
                observation_age=obs_age,
                observation_limit=obs_limit,
                stale=age > limit or age < 0 or obs_age > obs_limit,
                links=links,
            )
        )
    return results


@app.get("/api/quality", response_model=list[schemas.Quality])
def quality(db: DB):
    """Missing values count explicit gaps in supplied data, excluding entirely absent dates."""
    return [
        dict(
            source=b.source,
            **b.details,
            metrics=[m for m in METRICS if source_for(m) == b.source],
        )
        for b in batches(db)
    ]


@app.get("/api/forecast/{code}", response_model=Forecast)
def trade_forecast(
    code: str,
    db: DB,
    horizon: Literal["3", "6", "12"] = "6",
    metric: Literal["exports", "imports"] = "exports",
):
    """Experimental Statistics Canada paths and rolling scores in CAD millions."""
    data = require(series(db, [validate(code)]), code)
    try:
        return forecast(data.get(metric, {}), int(horizon)).model_copy(
            update=dict(vintage=vintage_id(db), market=code, flow=metric)
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/anomalies/{code}", response_model=Detection)
def anomalies(
    code: str,
    db: DB,
    metric: Literal["exports", "imports"] = "exports",
    threshold: Annotated[float, Query(ge=1, le=10)] = 3.5,
    cutoff: Annotated[float, Query(ge=0.5, le=1)] = 0.65,
):
    """Prior-only rolling median and Isolation Forest diagnostics. No labelled accuracy."""
    data = require(series(db, [validate(code)]), code)
    return detect(data.get(metric, {}), threshold, cutoff)


@app.post("/api/stress", response_model=list[Impact])
def stress_test(cases: Annotated[list[Exposure], Body(min_length=1, max_length=6)], db: DB):
    """Compare hypothetical CAD equivalents. Positive appreciation means more foreign units per CAD."""
    data = series(db, [c.code for c in cases])
    results = [stress(c, data) for c in cases]
    if None in results:
        raise HTTPException(503, "Missing currency quotes")
    return results


@app.post("/api/diversification", response_model=Comparison)
def portfolio_comparison(portfolio: Portfolio, db: DB):
    """Compare illustrative percentage allocations and market shocks. No recommendations."""
    return diversify(portfolio, series(db))


@app.get("/api/pipeline", response_model=schemas.Pipeline)
def pipeline(
    db: LiveDB,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Recent runs and source collection age. No administrative operations."""
    runs = db.scalars(select(Run).order_by(Run.started.desc()).offset(offset).limit(limit)).all()
    checks = freshness(db)
    return dict(runs=runs, freshness=checks)


@app.post("/api/analyst", response_model=Answer)
def analyst(question: Question, db: DB, request: Request):
    """Ask about selected markets. Optional private provider can only rank retrieved facts."""
    return analyze(
        question,
        series(db),
        configured_provider(request.headers.get("x-analyst-token")),
        vintage_id(db),
    )


@app.get("/api/live")
def live():
    return {"status": "ok"}


@app.get("/api/ready")
def readiness(db: LiveDB):
    """Active data usability. Stale collections are separately reviewable."""
    issues = problems(series(db))
    for source in SOURCES.keys() - set(db.scalars(select(Batch.source))):
        issues.setdefault(source, []).append("missing batch")
    if issues:
        raise HTTPException(503, issues)
    return {
        "status": "ok",
        "loaded": True,
        "stale": [x["source"] for x in freshness(db) if x["stale"]],
    }
