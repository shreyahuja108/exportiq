import json
import logging
import os
import sqlite3
from datetime import UTC, datetime

from dotenv import load_dotenv
from sqlalchemy import (
    JSON,
    URL,
    Float,
    ForeignKey,
    String,
    create_engine,
    delete,
    event,
    insert,
    select,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from backend.catalog import ROOT

load_dotenv(ROOT / ".env")


def configured_url():
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if os.getenv("POSTGRES_HOST"):
        return URL.create(
            "postgresql+psycopg",
            username=os.getenv("POSTGRES_USER", "exportiq"),
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.environ["POSTGRES_HOST"],
            database="exportiq",
        )
    return f"sqlite:///{ROOT}/data/exportiq.db"


@event.listens_for(Engine, "connect")
def sqlite_integrity(connection, _):
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA recursive_triggers=ON")


engine = create_engine(configured_url(), pool_pre_ping=True, hide_parameters=True)
logger = logging.getLogger("exportiq")
logger.setLevel(logging.INFO)
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.propagate = False


def log(event, **fields):
    logger.info(json.dumps(dict(time=datetime.now(UTC).isoformat(), event=event, **fields)))


class Base(DeclarativeBase):
    pass


class Observation(Base):
    __tablename__ = "observations"
    market: Mapped[str] = mapped_column(String(3), primary_key=True)
    metric: Mapped[str] = mapped_column(String(20), primary_key=True)
    period: Mapped[str] = mapped_column(String(10), primary_key=True)
    value: Mapped[float] = mapped_column(Float)
    source: Mapped[str]


class Batch(Base):
    __tablename__ = "batches"
    source: Mapped[str] = mapped_column(primary_key=True)
    ingested: Mapped[str]
    details: Mapped[dict] = mapped_column(JSON)


class Vintage(Base):
    __tablename__ = "vintages"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[bytes]
    created: Mapped[str]


class Active(Base):
    __tablename__ = "active_vintage"
    id: Mapped[int] = mapped_column(primary_key=True)
    digest: Mapped[str] = mapped_column(ForeignKey("vintages.digest"))


class Run(Base):
    __tablename__ = "pipeline_runs"
    id: Mapped[str] = mapped_column(primary_key=True)
    mode: Mapped[str]
    started: Mapped[str] = mapped_column(index=True)
    status: Mapped[str]
    duration_ms: Mapped[int | None]
    details: Mapped[dict] = mapped_column(JSON)
    vintage: Mapped[str | None] = mapped_column(ForeignKey("vintages.digest"))
    error: Mapped[str | None]


class Migration(Base):
    __tablename__ = "schema_versions"
    version: Mapped[int] = mapped_column(primary_key=True)


def persist(bundles, db=engine):
    from pipelines.runner import execute

    return execute(db, "provided", bundles=bundles)


def replace(session, bundles):
    for b in bundles:
        session.execute(delete(Observation).where(Observation.source == b.source))
        session.execute(
            insert(Observation),
            [dict(source=b.source, **r.model_dump()) for r in b.rows],
        )
        session.merge(
            Batch(
                source=b.source,
                ingested=b.ingested.isoformat(),
                details=dict(
                    count=len(b.rows),
                    missing=b.missing,
                    duplicates=b.duplicates,
                    urls=b.urls,
                    latest=max(r.period for r in b.rows),
                ),
            )
        )


def series(session, markets=None):
    if "archive" in session.info:
        return {k: v for k, v in session.info["archive"].items() if not markets or k in markets}
    query = select(Observation.market, Observation.metric, Observation.period, Observation.value)
    if markets:
        query = query.where(Observation.market.in_(markets))
    data = {}
    for code, key, period, value in session.execute(query.order_by(Observation.period)):
        data.setdefault(code, {}).setdefault(key, {})[period] = value
    return data
