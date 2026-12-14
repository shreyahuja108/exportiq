"""Real bundled vintage. Altered revisions are synthetic database fixtures."""

import pytest
from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import Batch, Observation, Run, Vintage, persist, replace
from pipelines.ingest import read_snapshot
from pipelines.runner import LOADERS, execute, migrate, writer
from pipelines.sources import retry_count


@pytest.fixture
def db(tmp_path):
    return create_engine("sqlite:///" + str(tmp_path / "monitor.db"))


def test_upgrade_idempotent_and_recovery(db):
    Observation.__table__.create(db)
    Batch.__table__.create(db)
    old = read_snapshot()
    with Session(db) as s, s.begin():
        replace(s, old)
    migrate(db)
    first = execute(db, "snapshot")
    with Session(db) as s:
        assert s.scalar(select(func.count()).select_from(Vintage)) == 1
        assert s.scalar(select(Run).where(Run.mode == "migration")).vintage == first
        with pytest.raises(IntegrityError):
            s.execute(delete(Vintage))
    p = old[0].rows[0]
    amount = p.value
    p.value += 1
    assert persist(old, db) != first
    assert execute(db, "restore", digest=first) == first
    with Session(db) as s:
        assert s.scalar(select(func.count()).select_from(Vintage)) == 2
        assert s.get(Observation, (p.market, p.metric, p.period)).value == amount


def test_exclusion_and_failure(db, monkeypatch):
    with writer(db), pytest.raises(RuntimeError, match="busy"):
        execute(db, "snapshot")
    first = execute(db, "snapshot")

    def broken(client):
        retry_count.set(2)
        raise ValueError("private diagnostic")

    monkeypatch.setitem(LOADERS, "Statistics Canada", broken)
    with pytest.raises(ValueError):
        execute(db, "live")
    with Session(db) as session:
        r = session.scalar(select(Run).where(Run.status == "failed"))
        assert r.error == "ValueError" and r.duration_ms >= 0
        assert r.details["Statistics Canada"]["retries"] == 2
        assert r.details["World Bank"]["status"] == "skipped"
        assert session.scalar(select(func.count()).select_from(Observation)) == 8959
    assert execute(db, "snapshot") == first
