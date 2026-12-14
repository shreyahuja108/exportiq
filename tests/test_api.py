import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend import main
from backend.catalog import MARKETS
from backend.database import persist
from pipelines.ingest import read_snapshot


@pytest.fixture(scope="module")
def api(tmp_path_factory):
    db = create_engine("sqlite:///" + str(tmp_path_factory.mktemp("db") / "test.db"))
    persist(read_snapshot(), db)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(main, "engine", db)
        with TestClient(main.app) as client:
            yield client


def test_empty_database(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "engine", create_engine("sqlite:///" + str(tmp_path / "empty.db")))
    monkeypatch.setenv("AUTO_SEED", "false")
    with TestClient(main.app) as api:
        assert not api.get("/api/health").json()["loaded"]
        assert not api.get("/api/overview").json()["markets"]
        assert api.get("/api/countries/USA").status_code == 503


def test_catalog_and_coverage(api):
    assert api.get("/api/health").json() == {"status": "ok", "loaded": True}
    assert len(api.get("/api/countries?limit=2&offset=1").json()["items"]) == 2
    fresh = api.get("/api/freshness").json()
    assert len(fresh) == 3
    assert all(s["latest"] and s["ingested"] for s in fresh)
    assert sum(s["count"] for s in api.get("/api/quality").json()) == sum(
        len(b.rows) for b in read_snapshot()
    )
    assert len(api.get("/openapi.json").json()["paths"]) == 10


def test_overview_and_timeline(api):
    r = api.get("/api/overview").json()
    assert len(r["markets"]) == len(MARKETS)
    period = r["timeline"][-2]["period"]
    prev = api.get("/api/overview?period=" + period).json()
    assert prev["period"] == period
    first = prev["markets"][0]
    rows = api.get(f"/api/countries/{first['code']}/history?metric=exports&limit=2").json()[
        "exports"
    ]
    assert len(rows) == 2 and rows[0]["value"] == first["exports"]


def test_compare_and_sensitivity(api):
    markets = api.get("/api/compare?codes=USA,JPN").json()
    assert [m["code"] for m in markets] == ["USA", "JPN"]
    base = api.get("/api/risk/JPN").json()
    assert base["score"] == markets[1]["risk"]
    new = api.get("/api/risk/JPN?inflation=45").json()
    assert new["score"] - base["score"] == pytest.approx(base["sensitivity"]["inflation"])
    assert "illustrative" in base["disclaimer"].lower()


@pytest.mark.parametrize("code", MARKETS)
def test_report_evidence(api, code):
    path = "/api/reports/" + code
    brief = api.get(path).json()
    assert api.get(path).json() == brief
    assert brief["evidence"]
    for i, item in enumerate(brief["evidence"], 1):
        assert f"[{i}]" in str(brief["sections"])
        assert item["source"] and item["period"]


@pytest.mark.parametrize(
    "path,status",
    [
        ("countries/ZZZ", 404),
        ("countries?limit=0", 422),
        ("countries/USA/history?metric=bad", 422),
        ("compare?codes=USA,USA", 422),
        ("compare?codes=USA", 422),
        ("risk/GBR?growth=101", 422),
        ("risk/GBR?inflation=0&growth=0&volatility=0", 422),
        ("risk/USA?volatility=nan", 422),
        ("overview?period=2001-01", 404),
        ("overview?period=2020-13", 422),
    ],
)
def test_validation(api, path, status):
    response = api.get("/api/" + path)
    assert response.status_code == status and response.json()["detail"]


def test_first_boot(tmp_path, monkeypatch):
    db = create_engine("sqlite:///" + str(tmp_path / "new.db"))
    monkeypatch.setattr(main, "engine", db)
    monkeypatch.setenv("AUTO_SEED", "true")
    for _ in range(2):
        with TestClient(main.app) as client:
            assert client.get("/api/health").json()["loaded"]
            assert len(client.get("/api/overview").json()["markets"]) == len(MARKETS)
