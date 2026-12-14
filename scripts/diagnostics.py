"""Count historical flags across the snapshot without inferring classification accuracy."""

import csv
import sys

from backend.anomalies import detect
from backend.catalog import MARKETS, TRADE
from pipelines.ingest import read_snapshot


def run():
    rows = next(b.rows for b in read_snapshot() if b.source == "Statistics Canada")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "code",
            "metric",
            "evaluated",
            "flagged",
            "median_flags",
            "forest_evaluated",
            "forest_flags",
            "both",
            "gaps",
        ]
    )
    for code in MARKETS:
        for metric in TRADE:
            data = {r.period: r.value for r in rows if r.market == code and r.metric == metric}
            result = detect(data)
            history = result.history
            out.writerow(
                [
                    code,
                    metric,
                    result.evaluated,
                    result.flagged,
                    sum(
                        r.mad is not None
                        and (abs(r.z) >= 3.5 if r.z is not None else r.center != r.change)
                        for r in history
                    ),
                    sum(r.isolation is not None for r in history),
                    sum(r.isolation is not None and r.isolation >= 0.65 for r in history),
                    sum(len(r.reasons) == 2 for r in history),
                    result.gaps,
                ]
            )


if __name__ == "__main__":
    run()
