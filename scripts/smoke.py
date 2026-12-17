"""Read-only checks against a running HTTP server. Pass its origin as the first argument."""

import sys

import httpx


def check(origin):
    with httpx.Client(base_url=origin, timeout=10) as client:

        def fetch(path):
            response = client.get("/api/" + path)
            response.raise_for_status()
            return response.json()

        assert fetch("live")["status"] == "ok"
        assert fetch("health")["loaded"]
        digest = fetch("vintages")["active"]
        assert not fetch(f"revisions?before={digest}&after={digest}")["changes"]
        assert fetch(f"reports/JPN?vintage={digest}")["vintage"] == digest
        catalog = fetch("countries")
        dashboard = fetch("overview")
        assert dashboard["timeline"] and len(dashboard["markets"]) == catalog["total"]
        first, second = catalog["items"][:2]
        code = first["code"]
        assert fetch("countries/" + code)["name"] == first["name"]
        assert fetch("countries/" + code + "/history?metric=fx")["fx"]
        assert len(fetch("compare?codes=" + code + "," + second["code"])) == 2
        assert len(fetch("risk/" + code)["parts"]) == 3
        assert fetch("reports/" + code)["evidence"]
        assert len(fetch("freshness")) == len(fetch("quality")) == 3
        assert fetch("ready")["loaded"]
        assert fetch("pipeline")["runs"]
        assert len(fetch("forecast/" + code + "?horizon=12")["predictions"]) == 12
        assert fetch("anomalies/" + code)["evaluated"] > 0

        def post(path, payload):
            response = client.post("/api/" + path, json=payload)
            response.raise_for_status()
            return response.json()

        assert (
            post(
                "stress",
                [dict(code=code, revenue=100, costs=50, exposed=100, hedge=100, appreciation=5)],
            )[0]["net_change"]
            == 0
        )
        assert (
            post(
                "diversification",
                dict(current={code: 100}, proposed={code: 50, second["code"]: 50}),
            )["hhi_change"]
            == -5000
        )
        assert post("analyst", dict(codes=[code], question="What is GDP growth?"))["evidence"]
        print("All 20 endpoints returned expected evidence.")


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000")
