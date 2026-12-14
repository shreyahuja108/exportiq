"""Run from the project root with python -m scripts.evaluate > docs/evaluation.csv."""

import csv
import sys

from backend.catalog import MARKETS, TRADE
from backend.forecast import HORIZONS, forecast
from pipelines.ingest import read_snapshot


def run():
    rows = next(b.rows for b in read_snapshot() if b.source == "Statistics Canada")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "code",
            "metric",
            "horizon",
            "as_of",
            "test_start",
            "model",
            "selected",
            "validation_mae",
            "validation_rmse",
            "validation_mape",
            "test_mae",
            "test_rmse",
            "test_mape",
            "selected_test_coverage",
        ]
    )
    for code in MARKETS:
        for metric in TRADE:
            data = {r.period: r.value for r in rows if r.market == code and r.metric == metric}
            for h in HORIZONS:
                result = forecast(data, h)
                for s in result.scores:
                    values = [*s.validation.model_dump().values(), *s.test.model_dump().values()]
                    out.writerow(
                        [
                            code,
                            metric,
                            h,
                            result.as_of,
                            result.test_start,
                            s.model,
                            s.model == result.model,
                            *(round(v, 6) if v is not None else "" for v in values),
                            round(result.test_coverage, 6) if s.model == result.model else "",
                        ]
                    )


if __name__ == "__main__":
    run()
