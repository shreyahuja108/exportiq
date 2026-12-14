"""Run from repository root with python -m pipelines.ingest [--snapshot | --save]."""

import argparse
import gzip

from pydantic import TypeAdapter

from backend.catalog import ROOT, SOURCES
from backend.database import engine, log
from pipelines.sources import Bundle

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
    mode.add_argument("--restore", metavar="SHA256", help="Restore an archived vintage")
    mode.add_argument("--migrate", action="store_true", help="Upgrade the local schema only")
    args = parser.parse_args()
    from pipelines.runner import execute, migrate

    try:
        if args.migrate:
            migrate(engine)
        else:
            execute(
                engine,
                "restore" if args.restore else "snapshot" if args.snapshot else "live",
                digest=args.restore,
                save=args.save,
            )
    except Exception as exc:
        log("command_failed", error=type(exc).__name__)
        raise SystemExit("Ingestion failed. Check the pipeline monitor and writer lock.") from None


if __name__ == "__main__":
    run()
