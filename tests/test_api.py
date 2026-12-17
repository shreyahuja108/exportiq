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
        db.dispose()


def test_empty_database(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "engine", create_engine("sqlite:///" + str(tmp_path / "empty.db")))
    monkeypatch.setenv("AUTO_SEED", "false")
    with TestClient(main.app) as api:
        assert not api.get("/api/health").json()["loaded"]
        assert api.get("/api/ready").status_code == 503
        assert not api.get("/api/overview").json()["markets"]
        assert api.get("/api/countries/USA").status_code == 503
    main.engine.dispose()


def test_catalog_and_coverage(api):
    assert api.get("/api/health").json() == {"status": "ok", "loaded": True}
    assert len(api.get("/api/countries?limit=2&offset=1").json()["items"]) == 2
    fresh = api.get("/api/freshness").json()
    assert len(fresh) == 3
    assert all(s["latest"] and s["ingested"] for s in fresh)
    assert sum(s["count"] for s in api.get("/api/quality").json()) == sum(
        len(b.rows) for b in read_snapshot()
    )
    assert {
        f"/api/{p}"
        for p in (
            "health",
            "overview",
            "countries",
            "countries/{code}",
            "countries/{code}/history",
            "reports/{code}",
            "risk/{code}",
            "compare",
            "quality",
            "freshness",
        )
    } <= api.get("/openapi.json").json()["paths"].keys()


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


@pytest.mark.parametrize("horizon", [3, 6, 12])
def test_forecast_api(api, horizon):
    path = f"/api/forecast/JPN?horizon={horizon}&metric=imports"
    r = api.get(path)
    assert r.status_code == 200, r.text
    assert len(r.json()["predictions"]) == horizon
    assert api.get("/api/forecast/JPN?horizon=4").status_code == 422


def test_anomalies(api):
    r = api.get("/api/anomalies/USA").json()
    assert r["evaluated"] > 0 and r["gaps"] == 0
    assert api.get("/api/anomalies/USA?cutoff=0").status_code == 422


def test_scenarios(api):
    a = dict(code="USA", revenue=500, costs=100, exposed=100, hedge=0, appreciation=-20)
    r = api.post("/api/stress", json=[a, a | dict(code="FRA", hedge=100)]).json()
    assert r[0]["net_change"] == 100 and r[1]["currency"] == "EUR" and r[1]["net_change"] == 0
    for invalid in ([], [a] * 7, [a | dict(exposed=101)]):
        assert api.post("/api/stress", json=invalid).status_code == 422
    p = dict(current={"USA": 100}, proposed={"JPN": 80, "CHN": 20})
    r = api.post("/api/diversification", json=p).json()
    assert r["hhi_change"] == -3200 and r["proposed"]["risk"] is not None


def test_monitor(api):
    p = api.get("/api/pipeline?limit=1").json()
    assert len(p["freshness"]) == 3
    assert p["runs"][0]["status"] == "success"
    assert len(p["runs"][0]["vintage"]) == 64
    assert not api.get("/api/pipeline?offset=1000").json()["runs"]


def test_analyst(api):
    q = dict(codes=["JPN", "USA"], question="Compare GDP, FX volatility and export growth")
    r = api.post("/api/analyst", json=q).json()
    assert {f["market"] for f in r["evidence"]} == {"JPN", "USA"}
    assert all(f["source"] and f["period"] for f in r["evidence"])
    q.update(codes=["USA"], question="3 month import forecast and anomalies")
    text = api.post("/api/analyst", json=q).text
    assert "3 months" in text and "flagged" in text
    q.update(
        question="Portfolio shock",
        scenario={"current": {"USA": 100}, "proposed": {"USA": 50, "GBR": 50}},
    )
    assert "-5,000" in api.post("/api/analyst", json=q).text


def test_security(api, monkeypatch):
    r = api.get("/api/ready", headers={"Origin": "https://example.invalid"})
    assert r.status_code == 200 and len(r.headers["X-Request-ID"]) == 32
    assert "Access-Control-Allow-Origin" not in r.headers
    assert r.headers["X-Frame-Options"] == "DENY"
    assert api.post("/api/analyst", json={"question": "x" * 17000}).status_code == 413
    assert api.post("/api/analyst", content="plain").status_code == 415
    r = api.post(
        "/api/diversification",
        content='{"current":{"USA":NaN}}',
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 422
    monkeypatch.setenv("PUBLIC_DEMO", "true")
    assert api.get("/api/pipeline").status_code == 404
    assert api.get("/api/vintages").status_code == 404
    assert api.get("/api/revisions").status_code == 404
    assert api.get("/api/overview?vintage=" + "0" * 64).status_code == 404
    assert api.post("/api/analyst", json={}).status_code == 404
    assert api.get("/api/overview").status_code == 200


def test_rate_window(monkeypatch):
    from backend.security import Guard

    monkeypatch.setenv("REQUESTS_PER_MINUTE", "1")
    guard = Guard(None)
    assert guard.admit("client", 0)
    assert not guard.admit("client", 59)
    assert guard.admit("client", 60)
