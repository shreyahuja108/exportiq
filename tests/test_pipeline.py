"""Synthetic malformed payloads and a real offline snapshot for database tests."""

from zipfile import BadZipFile

import httpx
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import Batch, Observation, persist
from pipelines.ingest import read_snapshot
from pipelines.sources import Point, fetch, normalize, statcan, valet, world_bank


@pytest.mark.parametrize(
    "market,metric,period,value",
    [
        ("ZZZ", "growth", "2020", 1),
        ("USA", "fx", "2020-01-01", 0),
        ("GBR", "exports", "2020-13", 30),
        ("USA", "gdp", "2020", float("nan")),
        ("GBR", "imports", "2020-01", -3),
        ("ALL", "inflation", "2020", 2),
        ("IND", "unknown", "2020", 1),
        ("JPN", "fx", "2021-2-1", 1),
    ],
)
def test_invalid_points(market, metric, period, value):
    with pytest.raises(ValueError):
        Point(market=market, metric=metric, period=period, value=value)


def test_normalize():
    a = ("USA", "growth", "2019", 2)
    rows, missing, duplicates = normalize([a, a, ("USA", "growth", "2018", None)])
    assert len(rows) == 1 and missing == duplicates == 1
    with pytest.raises(ValueError, match="Conflicting"):
        normalize([a, (*a[:3], 3)])


def test_retry(monkeypatch):
    monkeypatch.setattr("pipelines.sources.time.sleep", lambda _: None)
    codes = iter([429, 503, 200])
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(next(codes)))
    ) as client:
        assert fetch(client, "https://example.invalid").status_code == 200


def test_bad_request_is_not_retried():
    codes = iter([400])
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(next(codes)))
        ) as client,
        pytest.raises(httpx.HTTPStatusError),
    ):
        fetch(client, "https://example.invalid")


@pytest.mark.parametrize(
    "adapter,body,error",
    [
        (world_bank, [{"pages": 1, "total": 1}, [{"date": "2019"}]], ValueError),
        (world_bank, [{"pages": 2, "total": 1}, []], ValueError),
        (valet, {"observations": [{"FXUSDCAD": {"v": "oops"}, "d": "2020-01-01"}]}, ValueError),
        (valet, {"observations": []}, ValueError),
        (statcan, {}, BadZipFile),
    ],
)
def test_malformed_response(adapter, body, error):
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body))
        ) as client,
        pytest.raises(error),
    ):
        adapter(client)


def test_snapshot_repeat_and_rollback(tmp_path):
    db = create_engine("sqlite:///" + str(tmp_path / "test.db"))
    bundles = read_snapshot()
    persist(bundles, db)
    persist(bundles, db)
    count = sum(len(b.rows) for b in bundles)
    with Session(db) as session:
        assert session.scalar(select(func.count()).select_from(Observation)) == count
        assert len(session.scalars(select(Batch)).all()) == 3
    first = bundles[0].rows.pop()
    bundles[1].rows.append(bundles[1].rows[0])
    with pytest.raises(IntegrityError):
        persist(bundles, db)
    with Session(db) as session:
        assert (
            session.get(Observation, (first.market, first.metric, first.period)).value
            == first.value
        )
