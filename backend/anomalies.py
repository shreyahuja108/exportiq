"""Causal diagnostics of changes in seasonally adjusted trade. No outcome labels."""

from functools import lru_cache
from statistics import median
from threading import Lock

from pydantic import BaseModel, FiniteFloat

from backend.forecast import month
from backend.schemas import Observation

_locks = [Lock() for _ in range(16)]


class Diagnostic(Observation):
    change: FiniteFloat | None
    center: FiniteFloat | None
    mad: FiniteFloat | None
    z: FiniteFloat | None
    isolation: FiniteFloat | None
    reasons: list[str]


class Detection(BaseModel):
    history: list[Diagnostic]
    flagged: int
    evaluated: int
    gaps: int


@lru_cache(maxsize=32)
def diagnostics(items):
    from sklearn.ensemble import IsolationForest

    values = dict(items)
    changes = {}
    features = []
    forest = None
    results = []
    for i, (t, y) in enumerate(items):
        baseline = values.get(month(t, -12))
        previous = changes.get(month(t, -1))
        delta = y - baseline if baseline is not None else None
        center = mad = z = isolation = None
        if delta is not None:
            window = [changes[p] for j in range(1, 37) if (p := month(t, -j)) in changes]
            if len(window) >= 24:
                center = median(window)
                mad = median(abs(v - center) for v in window)
                if mad:
                    z = (delta - center) / (1.4826 * mad)
            changes[t] = delta
        # Refit in fixed blocks anchored to the start, never the end of the sample.
        if i % 12 == 0:
            prior = [f for period, f in features if period >= month(t, -60)]
            forest = None
            if len(prior) >= 36:
                forest = IsolationForest(n_estimators=64, random_state=17, n_jobs=1).fit(prior)
        if delta is not None and previous is not None:
            pair = [delta, delta - previous]
            if forest is not None:
                isolation = -float(forest.score_samples([pair])[0])
            features.append((t, pair))
        results.append(
            Diagnostic(
                period=t,
                value=y,
                change=delta,
                center=center,
                mad=mad,
                z=z,
                isolation=isolation,
                reasons=[],
            )
        )
    return results


def detect(values, threshold=3.5, cutoff=0.65):
    rows = []
    gaps = 0
    items = tuple(sorted(values.items()))
    # A changed slider can arrive before the initial (cold) request finishes.
    with _locks[hash(items) % len(_locks)]:
        history = diagnostics(items)
    for point in history:
        reasons = []
        if point.z is not None and abs(point.z) >= threshold:
            reasons.append(f"YoY change is {point.z:+.2f} scaled MADs from the prior median.")
        elif point.mad == 0 and point.change != point.center:
            reasons.append("YoY change differs from the prior median with zero MAD.")
        if point.isolation is not None and point.isolation >= cutoff:
            reasons.append(
                f"Unusual YoY change and shift since last month (isolation {point.isolation:.3f})."
            )
        if rows:
            prev = rows[-1].period
            gaps += (
                12 * (int(point.period[:4]) - int(prev[:4]))
                + int(point.period[-2:])
                - int(prev[-2:])
                - 1
            )
        rows.append(point.model_copy(update={"reasons": reasons}))
    return Detection(
        history=rows,
        flagged=sum(bool(r.reasons) for r in rows),
        evaluated=sum(r.center is not None or r.isolation is not None for r in rows),
        gaps=gaps,
    )
