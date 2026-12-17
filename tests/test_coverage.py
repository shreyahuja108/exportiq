"""Edits to bundled rows are synthetic regression fixtures."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select, update
from sqlalchemy.orm import Session

from backend import main
from backend.coverage import problems, unpack
from backend.database import Batch, Observation, Run, persist, series
from pipelines.ingest import read_snapshot


def test_truncation_rollback_and_revisions(tmp_path):
    db = create_engine("sqlite:///" + str(tmp_path / "db"))
    original = read_snapshot()
    digest = persist(original, db)
    candidate = read_snapshot()
    candidate[0].rows = [r for r in candidate[0].rows if r.period == "2026-10"]
    assert len(candidate[0].rows) == 26
    with pytest.raises(ValueError, match="coverage"):
        persist(candidate, db)
    with Session(db) as s:
        assert series(s) == unpack(original)
        assert s.scalar(select(Run).where(Run.status == "failed")).details["Statistics Canada"][
            "issues"
        ]
    candidate = read_snapshot()
    trade, fx, annual = candidate
    trade.rows[0].value += 1
    last = next(r for r in trade.rows if r.period == "2026-10")
    trade.rows.append(last.model_copy(update={"period": "2026-11"}))
    annual.rows.append(
        next(r for r in annual.rows if r.metric == "inflation" and r.market == "USA").model_copy(
            update={"period": "2025"}
        )
    )
    fx.rows = [r for r in fx.rows if r.period != "2025-06-25"] + [
        r.model_copy(update={"period": "2026-12-14"}) for r in fx.rows if r.period == "2026-12-11"
    ]
    new = persist(candidate, db)
    assert new != digest and persist(candidate, db) == new


@pytest.mark.parametrize("key", ["exports", "imports", "fx", "growth"])
def test_gaps_and_removals(key):
    data = unpack(read_snapshot())
    new = unpack(read_snapshot())
    row = new["USA"][key]
    del row[sorted(row)[3]]
    assert problems(new, data)
    del new["USA"][key]
    assert problems(new)


def test_disjoint_and_stale(tmp_path, monkeypatch):
    db = create_engine("sqlite:///" + str(tmp_path / "db"))
    monkeypatch.setattr(main, "engine", db)
    with TestClient(main.app) as client:
        with Session(db) as s, s.begin():
            s.execute(update(Batch).values(ingested="2000-01-01T00:00:00+00:00"))
        assert len(client.get("/api/ready").json()["stale"]) == 3
        with Session(db) as s, s.begin():
            s.execute(
                delete(Observation).where(
                    Observation.market == "ALL", Observation.metric == "imports"
                )
            )
        assert "common national" in client.get("/api/ready").text
        assert client.get("/api/ready").status_code == 503
        assert client.get("/api/live").status_code == 200
    data = unpack(read_snapshot())
    data["ALL"]["imports"] = {
        str(int(t[:4]) - 30) + t[4:]: v for t, v in data["ALL"]["imports"].items()
    }
    assert "common national" in str(problems(data))
