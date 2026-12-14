"""Read-only checks against a running HTTP server. Pass its origin as the first argument."""

import sys

import httpx


def check(origin):
    with httpx.Client(base_url=origin, timeout=10) as client:

        def fetch(path):
            response = client.get("/api/" + path)
            response.raise_for_status()
            return response.json()

        assert fetch("health")["loaded"]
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
        print("All 10 endpoints returned expected evidence.")


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000")
