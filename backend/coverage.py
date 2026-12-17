"""Shared activation and readiness policy. Compare keys, never economic values."""

from datetime import date
from itertools import pairwise

from backend.catalog import MARKETS, METRICS, TRADE, source_for
from backend.forecast import month


def unpack(bundles):
    data = {}
    for b in bundles:
        for r in b.rows:
            data.setdefault(r.market, {}).setdefault(r.metric, {})[r.period] = r.value
    return data


def problems(data, active=None):
    issues = {}
    for code in [*MARKETS, "ALL"]:
        for key in TRADE if code == "ALL" else METRICS:
            times = sorted(data.get(code, {}).get(key, {}))
            old = set((active or {}).get(code, {}).get(key, {}))
            removed = old.difference(times)
            issue = None
            if key in TRADE:
                if len(times) < 96:
                    issue = "requires 96 monthly observations"
                elif any(month(a, 1) != b for a, b in pairwise(times)):
                    issue = "monthly gap"
            elif key == "fx":
                if len(times) < 61 or len(times) < len(old):
                    issue = "short FX window"
                elif any(
                    (date.fromisoformat(b) - date.fromisoformat(a)).days > 7
                    for a, b in pairwise(times)
                ):
                    issue = "FX gap over seven days"
                elif removed and max(removed) < times[0] and max(times) > max(old):
                    removed.clear()
            elif len(times) < 5:
                issue = "requires five annual observations"
            elif any(int(b) - int(a) > 2 for a, b in pairwise(times)):
                issue = "multiple consecutive missing years"
            if issue or removed:
                issues.setdefault(source_for(key), []).append(
                    f"{code} {key} {issue or 'historical removal'}"
                )
    national = data.get("ALL", {})
    if len(national.get("exports", {}).keys() & national.get("imports", {}).keys()) < 96:
        issues.setdefault(source_for("exports"), []).append("insufficient common national months")
    return issues
