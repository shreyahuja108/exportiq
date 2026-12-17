"""Equal-weight task summaries are distinct from pooling individual origin-lead pairs."""

import csv
import gzip
import sys
from itertools import groupby
from math import sqrt
from operator import itemgetter
from statistics import mean

from backend.forecast import MODELS


def scores(rows, baseline):
    errors = [float(r["absolute"]) for r in rows]
    scales = [float(r["scale"]) for r in rows]
    squares = [float(r["scale2"]) for r in rows]
    values = [float(r["observed"]) for r in rows]
    mse = [float(r["squared"]) for r in rows]

    def ratio(a, b):
        return mean(x / y for x, y in zip(a, b, strict=True)) if min(b) > 0 else None

    rmsse = ratio(mse, squares)
    bounded = all(r["lower"] not in (None, "") for r in rows)
    return dict(
        n=len(rows),
        mae=mean(errors),
        rmse=sqrt(mean(mse)),
        mape=100 * ratio(errors, values) if min(values) > 0 else None,
        mase=ratio(errors, scales),
        rmsse=sqrt(rmsse) if rmsse is not None else None,
        relative_mae=mean(errors) / baseline if baseline else None,
        coverage=100
        * mean(float(r["lower"]) <= float(r["observed"]) <= float(r["upper"]) for r in rows)
        if bounded
        else None,
        width=mean(float(r["upper"]) - float(r["lower"]) for r in rows) if bounded else None,
        max_error=max(errors),
        mae_excluding_largest=(sum(errors) - max(errors)) / (len(errors) - 1)
        if len(errors) > 1
        else None,
    )


def summarize(stream):
    for keys, group in groupby(stream, itemgetter("market", "flow", "horizon", "end")):
        market, flow, h, end = keys
        rows = list(group)
        for block in ("selection", "calibration", "evaluation"):
            sample = [r for r in rows if r["block"] == block]
            for lead in ["all", *map(str, range(1, int(h) + 1))]:
                subset = [r for r in sample if lead == "all" or r["lead"] == lead]
                baseline = mean(float(r["absolute"]) for r in subset if r["model"] == MODELS[0])
                for model in MODELS:
                    group_rows = [r for r in subset if r["model"] == model]
                    result = scores(group_rows, baseline)
                    yield dict(
                        market=market,
                        flow=flow,
                        horizon=h,
                        end=end,
                        block=block,
                        lead=lead,
                        model=model,
                        selected=group_rows[0]["selected"],
                        worse_than_naive=result["mae"] > baseline,
                        **{
                            k: round(v, 6) if isinstance(v, float) else v for k, v in result.items()
                        },
                    )


if __name__ == "__main__":
    with gzip.open(sys.argv[1], "rt") as stream:
        writer = None
        for row in summarize(csv.DictReader(stream)):
            if not writer:
                writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
