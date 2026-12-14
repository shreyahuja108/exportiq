"""Local sequential HTTP timings including response transfer. No parallel load."""

import sys
import time
from statistics import median

import httpx

if __name__ == "__main__":
    origin = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    with httpx.Client(base_url=origin, timeout=15) as client:
        for path in ["overview", "forecast/JPN?horizon=6", "anomalies/JPN", "pipeline"]:
            times = []
            for _ in range(11):
                start = time.perf_counter()
                client.get("/api/" + path).raise_for_status()
                times.append(1000 * (time.perf_counter() - start))
            print(
                f"{path} · first {times[0]:.2f} ms · median of next ten {median(times[1:]):.2f} ms"
            )
