"""Independent arithmetic against the immutable V2 table."""

import csv
import gzip
from collections import defaultdict
from math import sqrt
from statistics import mean

import pytest

from backend.forecast import month


def test_all_v2_metrics_from_origins():
    groups = defaultdict(list)
    with gzip.open("docs/origins_v2.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            assert r["train_end"] == r["origin"] == month(r["train_start"], int(r["n"]) - 1)
            assert r["target"] == month(r["origin"], int(r["lead"]))
            assert float(r["residual"]) == float(r["predicted"]) - float(r["observed"])
            groups[r["market"], r["flow"], r["horizon"], r["model"], r["block"]].append(r)
    with open("docs/evaluation.csv") as f:
        for task in csv.DictReader(f):
            for prefix, block in [("validation", "selection"), ("test", "evaluation")]:
                rows = groups.pop(
                    (task["code"], task["metric"], task["horizon"], task["model"], block)
                )
                assert all(r["selected"] == task["selected"] for r in rows)
                errors = [float(r["residual"]) for r in rows]
                for name, value in dict(
                    mae=mean(map(abs, errors)),
                    rmse=sqrt(mean(e * e for e in errors)),
                    mape=100
                    * mean(
                        abs(e / float(r["observed"])) for e, r in zip(errors, rows, strict=True)
                    ),
                ).items():
                    assert float(task[prefix + "_" + name]) == pytest.approx(value, abs=5.01e-7)
                if block == "evaluation" and task["selected"] == "True":
                    coverage = 100 * mean(
                        float(r["lower"]) <= float(r["observed"]) <= float(r["upper"]) for r in rows
                    )
                    assert float(task["selected_test_coverage"]) == pytest.approx(
                        coverage, abs=5.01e-7
                    )
    assert not groups
