"""Reconstructible forecast ledger. Redirect stdout to a gzip file."""

import csv
import gzip
import hashlib
import io
import sys

import numpy as np

from backend.catalog import MARKETS, TRADE
from backend.coverage import unpack
from backend.forecast import HORIZONS, MODELS, forecast, month, predict
from pipelines.ingest import read_snapshot
from pipelines.runner import canonical_bytes


def experiment(values, h, method):
    periods = sorted(values)
    x = np.array([values[t] for t in periods], dtype=float)
    # Validate calendar and training length through the production contract.
    production = forecast(values, h)
    test = len(x) - 12
    if method not in ("v2-expanding", "v3-separated"):
        raise ValueError("Unknown experiment")
    separate = method == "v3-separated"
    calibration = range(test - h - 23, test - h + 1)
    stop = calibration.start if separate else test
    select = range(stop - h - 23, stop - h + 1)
    if select.start < 48:
        raise ValueError("Insufficient training for separated blocks")
    blocks = {"selection": select}
    if separate:
        blocks["calibration"] = calibration
    blocks["evaluation"] = range(test, len(x) - h + 1)
    predictions = {t: predict(x[:t], h) for block in blocks.values() for t in block}
    errors = np.array([predictions[t] - x[t : t + h] for t in select])
    winner = int(np.abs(errors).mean(axis=(0, 2)).argmin())
    if not separate:
        assert MODELS[winner] == production.model
    calibration_errors = np.array([predictions[t] - x[t : t + h] for t in calibration])
    scales = np.array([np.abs(x[12:t] - x[: t - 12]).mean() for t in calibration])
    scaled = separate and np.all(scales > 0)
    if scaled:
        calibration_errors = calibration_errors / scales[:, None, None]
    radii = np.quantile(abs(calibration_errors), 0.9, axis=0, method="higher")
    for block, origins in blocks.items():
        for t in origins:
            train = x[:t]
            delta = train[12:] - train[:-12]
            scale = np.abs(delta).mean()
            scale2 = (delta**2).mean()
            for i, model in enumerate(MODELS):
                for j, y in enumerate(predictions[t][i]):
                    actual = x[t + j]
                    e = y - actual
                    radius = radii[i, j] if block == "evaluation" else None
                    if scaled and radius is not None:
                        radius = radius * scale if scale > 0 else None
                    yield dict(
                        method=method,
                        block=block,
                        model=model,
                        horizon=h,
                        selected=i == winner,
                        origin=periods[t - 1],
                        lead=j + 1,
                        target=month(periods[t - 1], j + 1),
                        train_start=periods[0],
                        train_end=periods[t - 1],
                        n=t,
                        observed=actual,
                        predicted=y,
                        residual=e,
                        absolute=abs(e),
                        squared=e**2,
                        scale=scale,
                        scale2=scale2,
                        lower=max(0, y - radius) if radius is not None else None,
                        upper=y + radius if radius is not None else None,
                    )


def records(method="v2-expanding"):
    bundles = read_snapshot()
    vintage = hashlib.sha256(canonical_bytes(bundles)).hexdigest()
    data = unpack(bundles)
    for code in MARKETS:
        for flow in TRADE:
            for h in HORIZONS:
                values = data[code][flow]
                if method == "v2-expanding":
                    for row in experiment(values, h, method):
                        yield dict(vintage=vintage, market=code, flow=flow, **row)
                else:
                    for n in (len(values) - 12, len(values)):
                        subset = {t: values[t] for t in sorted(values)[:n]}
                        for row in experiment(subset, h, method):
                            yield dict(
                                vintage=vintage, market=code, flow=flow, end=max(subset), **row
                            )


def write(rows):
    with (
        gzip.GzipFile(filename="", mode="wb", fileobj=sys.stdout.buffer, mtime=0) as stream,
        io.TextIOWrapper(stream, encoding="utf-8", newline="") as f,
    ):
        writer = None
        for row in rows:
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)


if __name__ == "__main__":
    write(records(*sys.argv[1:]))
