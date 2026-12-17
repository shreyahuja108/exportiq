"""Synthetic event benchmark. Only months eligible for BOTH detectors enter counts."""

import csv
import sys
from time import perf_counter

import numpy as np

from backend.anomalies import detect, diagnostics
from backend.forecast import month


def fixture(seed, sigma, size):
    rng = np.random.default_rng(seed)
    # Integer seasonality and trend preserve exact zero-MAD arithmetic at sigma=0.
    x = np.array([1000 + i + 5 * (i % 12) for i in range(144)]) + rng.normal(0, sigma, 144)
    x[64] += 200
    events = [(80, 1, 1), (94, 4, -1), (112, 1, -1), (130, 4, 1)]
    for start, duration, sign in events:
        x[start : start + duration] += sign * size * max(sigma, 1)
    return {month("2000-01", i): v for i, v in enumerate(x) if i not in (28, 71, 104)}, events


def benchmark():
    for seed in (7, 17, 41):
        for sigma in (0, 3, 18):
            for size in (3, 8):
                data, events = fixture(seed, sigma, size)
                diagnostics.cache_clear()
                start = perf_counter()
                r = detect(data)
                cold = perf_counter() - start
                start = perf_counter()
                assert detect(data) == r
                warm = perf_counter() - start
                print(f"cold={cold:.6f} warm={warm:.6f}", file=sys.stderr)
                eligible = {
                    p.period: p for p in r.history if p.mad is not None and p.isolation is not None
                }
                mad = {
                    t
                    for t, p in eligible.items()
                    if (abs(p.z) >= 3.5 if p.z is not None else p.center != p.change)
                }
                forest = {t for t, p in eligible.items() if p.isolation >= 0.65}
                windows = [
                    {month("2000-01", i): i - s for i in range(s, s + d)} for s, d, _ in events
                ]
                quiet = set(eligible).difference(*windows, {month("2000-01", 64)})
                meta = dict(seed=seed, sigma=sigma, size=size)
                for name, flags, other in [
                    ("MAD", mad, forest),
                    ("Forest", forest, mad),
                    ("Union", mad | forest, mad),
                ]:
                    yield dict(
                        **meta,
                        detector=name,
                        window="quiet",
                        sign="",
                        eligible=len(quiet),
                        alerts=len(quiet & flags),
                        delay=None,
                        incremental_alerts=len(quiet & (flags - other)),
                        incremental_event=None,
                    )
                    for (_s, d, sign), window in zip(events, windows, strict=True):
                        hit = flags & window.keys()
                        yield dict(
                            **meta,
                            detector=name,
                            window="spike" if d == 1 else "sustained",
                            sign=sign,
                            eligible=len(eligible.keys() & window.keys()),
                            alerts=len(hit),
                            delay=min((window[t] for t in hit), default=None),
                            incremental_alerts=len(hit - other),
                            incremental_event=int(bool(hit) and not other.intersection(window)),
                        )


if __name__ == "__main__":
    writer = None
    for r in benchmark():
        if not writer:
            writer = csv.DictWriter(sys.stdout, fieldnames=list(r), lineterminator="\n")
            writer.writeheader()
        writer.writerow(r)
