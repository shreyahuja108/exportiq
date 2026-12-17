"""Only use TEST_POSTGRES_URL on a disposable, empty cluster. Changes are synthetic."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, inspect, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from backend import main
from backend.database import Active, Batch, Observation, Run, Vintage, persist, replace, series
from backend.vintages import differences
from pipelines.bootstrap import provision
from pipelines.ingest import read_snapshot
from pipelines.runner import execute, migrate, writer


def test_metadata_and_removals():
    a, b = read_snapshot(), read_snapshot()
    b[0].ingested += timedelta(days=1)
    diff = differences(a, b)
    assert diff["metadata_only"] and diff["counts"]["revised"] == 0
    b[0].rows.pop()
    b[1].rows.append(b[1].rows[0].model_copy(update={"period": "2026-12-14"}))
    diff = differences(a, b)
    assert diff["counts"]["added"] == diff["counts"]["removed"] == 1


@pytest.mark.parametrize(
    "engine", ["sqlite"] + (["postgresql"] if os.getenv("TEST_POSTGRES_URL") else [])
)
def test_migration_and_reader(engine, tmp_path, monkeypatch):
    pg = engine == "postgresql"
    db = create_engine(
        os.environ["TEST_POSTGRES_URL"] if pg else "sqlite:///" + str(tmp_path / "replay.db")
    )
    assert not inspect(db).get_table_names()
    Observation.__table__.create(db)
    Batch.__table__.create(db)
    a = read_snapshot()
    with Session(db) as session, session.begin():
        replace(session, a)
    migrate(db)
    migrate(db)
    with Session(db) as session:
        assert session.get(Active, 1).digest == session.scalar(select(Run.vintage))
    first = execute(db, "snapshot")
    with writer(db), pytest.raises(RuntimeError, match="busy"):
        execute(db, "snapshot")
    for stmt in (
        delete(Vintage),
        update(Vintage).values(payload=b"bad"),
        update(Active).values(digest="f" * 64),
    ):
        with pytest.raises(DBAPIError), db.begin() as con:
            con.execute(stmt)
    if pg:
        provision(db)
        reader = create_engine(
            db.url.set(username="exportiq_reader", password=os.environ["READER_PASSWORD"])
        )
        with reader.connect() as con:
            assert con.scalar(text("SHOW transaction_read_only")) == "on"
            assert not con.scalar(text("SELECT has_table_privilege('vintages','SELECT')"))
            assert not con.scalar(text("SELECT has_table_privilege('observations','INSERT')"))
            assert not con.scalar(text("SELECT has_table_privilege('active_vintage','UPDATE')"))
    else:
        reader = create_engine(f"sqlite:///file:{db.url.database}?mode=ro&uri=true")
        with pytest.raises(DBAPIError), reader.begin() as con:
            con.execute(delete(Observation))
    monkeypatch.setattr(main, "engine", reader)
    monkeypatch.setenv("INIT_SCHEMA", "false")
    with TestClient(main.app) as api:
        path = "/api/reports/USA"
        original = api.get(path).json()
        assert original["vintage"] == first
        row = next(
            r
            for r in a[0].rows
            if r.market == "USA" and r.metric == "exports" and r.period == "2026-10"
        )
        row.value += 1
        second = persist(a, db)
        assert second != first
        a[0].rows.pop()
        with pytest.raises(ValueError):
            persist(a, db)
        current = api.get(path).json()
        assert current["vintage"] == second and current["sections"] != original["sections"]
        diff = api.get(f"/api/revisions?before={first}&after={second}").json()
        assert diff["counts"] == dict(added=0, removed=0, unchanged=8958, revised=1)
        assert diff["changes"][0]["after"] == row.value
        with ThreadPoolExecutor(3) as pool:

            def fetch(d):
                return api.get(path + "?vintage=" + d).json()

            assert list(pool.map(fetch, [first, second, first])) == [original, current, original]
        assert api.get("/api/vintages").json()["active"] == second
        assert api.get(path + "?vintage=" + "0" * 64).status_code == 404
        assert api.get(path + "?vintage=bad").status_code == 422
        with Session(db) as session, session.begin():
            assert series(session)["USA"]["exports"][row.period] == row.value
            session.add(Vintage(digest="a" * 64, payload=b"invalid", created="fixture"))
            session.flush()
            session.add(
                Run(
                    id="bad",
                    mode="synthetic",
                    status="success",
                    started="fixture",
                    details={},
                    vintage="a" * 64,
                )
            )
        assert api.get(path + "?vintage=" + "a" * 64).status_code == 503
    reader.dispose()
    db.dispose()
