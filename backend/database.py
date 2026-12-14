import json
import logging
import os
from datetime import UTC, datetime

from dotenv import load_dotenv
from sqlalchemy import JSON, URL, Float, String, create_engine, delete, insert, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from backend.catalog import ROOT

load_dotenv(ROOT / ".env")


def configured_url():
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if os.getenv("POSTGRES_HOST"):
        return URL.create(
            "postgresql+psycopg",
            username="exportiq",
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.environ["POSTGRES_HOST"],
            database="exportiq",
        )
    return f"sqlite:///{ROOT}/data/exportiq.db"


engine = create_engine(configured_url(), pool_pre_ping=True)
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


def persist(bundles, db=engine):
    Base.metadata.create_all(db)
    with Session(db) as session, session.begin():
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
    query = select(Observation.market, Observation.metric, Observation.period, Observation.value)
    if markets:
        query = query.where(Observation.market.in_(markets))
    data = {}
    for code, key, period, value in session.execute(query.order_by(Observation.period)):
        data.setdefault(code, {}).setdefault(key, {})[period] = value
    return data
