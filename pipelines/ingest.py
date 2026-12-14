"""Run from repository root with python -m pipelines.ingest [--snapshot | --save]."""

import argparse
import gzip

import httpx
from pydantic import TypeAdapter

from backend.catalog import ROOT, SOURCES
from backend.database import log, persist
from pipelines.sources import Bundle, statcan, valet, world_bank

SNAPSHOT = ROOT / "data" / "observations.json.gz"
adapter = TypeAdapter(list[Bundle])


def read_snapshot():
    bundles = adapter.validate_json(gzip.decompress(SNAPSHOT.read_bytes()))
    if sorted(b.source for b in bundles) != sorted(SOURCES):
        raise ValueError("Invalid source set")
    return bundles


def run():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--snapshot", action="store_true", help="Restore included evidence offline")
    mode.add_argument("--save", action="store_true", help="Also update compressed offline snapshot")
    args = parser.parse_args()
    if args.snapshot:
        bundles = read_snapshot()
    else:
        bundles = []
        with httpx.Client(timeout=35, follow_redirects=True) as client:
            for loader in (statcan, valet, world_bank):
                log("fetch", source=loader.__name__)
                b = loader(client)
                log("validated", source=b.source, count=len(b.rows), missing=b.missing)
                bundles.append(b)
    persist(bundles)
    if args.save:
        SNAPSHOT.write_bytes(gzip.compress(adapter.dump_json(bundles), mtime=0))
    log("loaded", rows=sum(len(b.rows) for b in bundles))


if __name__ == "__main__":
    run()
