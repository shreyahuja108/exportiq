"""Stream a regenerated gzip ledger on stdin against its committed reference."""

import csv
import gzip
import math
import sys
from itertools import zip_longest
from operator import itemgetter

PREFIX = "vintage market flow".split()
SUFFIX = (
    "method block model horizon selected origin lead target train_start train_end n observed "
    "predicted residual absolute squared scale scale2 lower upper"
).split()
CALCULATED = set("predicted residual absolute squared scale scale2 lower upper".split())
BOUNDS = {"lower", "upper"}


def number(value, field):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError(f"nonfinite {field}")
    return x


def check_row(expected, actual, columns):
    for field in columns:
        a, b = expected[field], actual[field]
        if field in BOUNDS and expected["block"] != "evaluation":
            if a or b:
                raise ValueError(f"expected empty {field}")
            continue
        if not a or not b:
            raise ValueError(f"missing {field}")
        if field in CALCULATED:
            x, y = number(a, field), number(b, field)
            if field == "squared":
                # Propagate the permitted residual error through x², including near zero.
                close = math.isclose(math.sqrt(x), math.sqrt(y), rel_tol=2e-15, abs_tol=5e-11)
            else:
                floor = 0 if field in {"scale", "scale2"} else 5e-11
                close = math.isclose(x, y, rel_tol=2e-15, abs_tol=floor)
        else:
            if field == "observed":
                number(a, field)
            close = a == b
        if not close:
            raise ValueError(f"{field}: expected {a[:64]!r}, got {b[:64]!r}")
    for row in (expected, actual):
        e = float(row["predicted"]) - float(row["observed"])
        if float(row["residual"]) != e or float(row["absolute"]) != abs(e):
            raise ValueError("inconsistent residual or absolute error")
        if not math.isclose(float(row["squared"]), e * e, rel_tol=5e-16):
            raise ValueError("inconsistent squared error")


def compare(reference, regenerated, version):
    extra = ["end"] if version == "v3" else []
    columns = PREFIX + extra + SUFFIX
    key = itemgetter(*PREFIX, *extra, "method", "block", "model", "horizon", "origin", "lead")
    left, right = csv.reader(reference, strict=True), csv.reader(regenerated, strict=True)
    if next(left, None) != columns or next(right, None) != columns:
        raise ValueError("unexpected column names or order")
    seen = set()
    for line, (a, b) in enumerate(zip_longest(left, right), 2):
        if a is None or b is None:
            raise ValueError(f"row count mismatch at line {line}")
        if len(a) != len(columns) or len(b) != len(columns):
            raise ValueError(f"wrong column count at line {line}")
        expected = dict(zip(columns, a, strict=True))
        actual = dict(zip(columns, b, strict=True))
        identity = key(expected)
        if identity in seen:
            raise ValueError(f"duplicate key at line {line}")
        seen.add(identity)
        try:
            check_row(expected, actual, columns)
        except ValueError as exc:
            raise ValueError(f"line {line} {str(identity)[:180]}: {str(exc)[:200]}") from exc
    if not seen:
        raise ValueError("empty ledger")
    return len(seen)


if __name__ == "__main__":
    version = sys.argv[1]
    try:
        with (
            gzip.open(f"docs/origins_{version}.csv.gz", "rt", newline="") as reference,
            gzip.open(sys.stdin.buffer, "rt", newline="") as regenerated,
        ):
            print(version, compare(reference, regenerated, version), "rows verified")
    except (ValueError, csv.Error, OSError, EOFError) as exc:
        sys.exit(f"{version}: {str(exc)[:450]}")
