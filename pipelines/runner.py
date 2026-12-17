"""Single-writer orchestration, resumable V1 upgrade and content-addressed archives."""

import gzip
import hashlib
import os
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from backend.catalog import SOURCES
from backend.coverage import problems, unpack
from backend.database import (
    Active,
    Base,
    Batch,
    Migration,
    Observation,
    Run,
    Vintage,
    log,
    replace,
    series,
)
from pipelines.sources import Bundle, Point, retry_count, statcan, valet, world_bank

LOADERS = {"Statistics Canada": statcan, "Bank of Canada": valet, "World Bank": world_bank}


def now():
    return datetime.now(UTC).isoformat()


@contextmanager
def writer(db):
    if db.dialect.name == "postgresql":
        with db.begin() as connection:
            if not connection.scalar(text("select pg_try_advisory_xact_lock(482115)")):
                raise RuntimeError("Pipeline busy")
            yield
    elif db.url.database in (None, ":memory:"):
        yield
    else:
        import fcntl

        with open(db.url.database + ".lock", "a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("Pipeline busy") from exc
            yield


def canonical_bytes(bundles):
    from pipelines.ingest import adapter

    ordered = [
        b.model_copy(update={"rows": sorted(b.rows, key=lambda r: (r.market, r.metric, r.period))})
        for b in sorted(bundles, key=lambda b: b.source)
    ]
    return adapter.dump_json(ordered)


def archive(session, bundles):
    raw = canonical_bytes(bundles)
    digest = hashlib.sha256(raw).hexdigest()
    existing = session.get(Vintage, digest)
    if existing is not None and gzip.decompress(existing.payload) != raw:
        raise ValueError("Corrupted vintage")
    if existing is None:
        session.add(Vintage(digest=digest, created=now(), payload=gzip.compress(raw, mtime=0)))
        session.flush()
    return digest


def restore(db, digest):
    from pipelines.ingest import adapter

    with Session(db) as session:
        v = session.get(Vintage, digest)
        if not v:
            raise ValueError("Vintage unavailable")
        raw = gzip.decompress(v.payload)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Corrupted vintage")
        return adapter.validate_json(raw)


def stats(b):
    return dict(
        count=len(b.rows),
        missing=b.missing,
        duplicates=b.duplicates,
        latest=max(r.period for r in b.rows),
    )


def migrate_v3(session):
    if session.get(Migration, 3):
        return
    if session.bind.dialect.name == "postgresql":
        session.execute(
            text("""CREATE OR REPLACE FUNCTION public.exportiq_archive(wanted text)
        RETURNS bytea LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
        SELECT v.payload FROM public.vintages v WHERE v.digest=wanted AND EXISTS
        (SELECT 1 FROM public.pipeline_runs r WHERE r.vintage=v.digest AND r.status='success')
        $$""")
        )
        session.execute(text("REVOKE ALL ON FUNCTION public.exportiq_archive(text) FROM PUBLIC"))
    digest = session.scalar(
        select(Run.vintage).where(Run.status == "success").order_by(Run.started.desc()).limit(1)
    )
    if digest:
        session.merge(Active(id=1, digest=digest))
    session.add(Migration(version=3))


def migrate_locked(db):
    Base.metadata.create_all(db)
    with Session(db) as session, session.begin():
        if session.get(Migration, 2):
            migrate_v3(session)
            return
        # Abort changes to archived rows even if issued outside the ORM.
        if db.dialect.name == "sqlite":
            for operation in ("UPDATE", "DELETE"):
                session.execute(
                    text(f"""CREATE TRIGGER IF NOT EXISTS forbid_{operation}_vintage
                  BEFORE {operation} ON vintages BEGIN SELECT RAISE(ABORT,'immutable vintage'); END""")
                )
        else:
            session.execute(
                text("""CREATE OR REPLACE FUNCTION forbid_vintage() RETURNS trigger
              LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'immutable vintage'; END; $$""")
            )
            session.execute(
                text("""CREATE OR REPLACE TRIGGER immutable_vintage BEFORE UPDATE OR DELETE
              ON vintages FOR EACH ROW EXECUTE FUNCTION forbid_vintage()""")
            )
        legacy = []
        for b in session.scalars(select(Batch)):
            rows = session.scalars(select(Observation).where(Observation.source == b.source))
            legacy.append(
                Bundle(
                    source=b.source,
                    ingested=b.ingested,
                    **b.details,
                    rows=[Point.model_validate(r, from_attributes=True) for r in rows],
                )
            )
        if legacy:
            digest = archive(session, legacy)
            session.add(
                Run(
                    id=uuid4().hex,
                    mode="migration",
                    started=now(),
                    status="success",
                    vintage=digest,
                    details={b.source: dict(status="archived", **stats(b)) for b in legacy},
                )
            )
        session.add(Migration(version=2))
        migrate_v3(session)


def migrate(db):
    with writer(db):
        migrate_locked(db)


def record(db, ident, **changes):
    with Session(db) as session, session.begin():
        session.execute(update(Run).where(Run.id == ident).values(**changes))


def execute(db, mode, *, bundles=None, digest=None, save=False):
    from pipelines.ingest import SNAPSHOT, adapter, read_snapshot

    with writer(db):
        migrate_locked(db)
        started = time.monotonic()
        ident = uuid4().hex
        details = {s: dict(status="pending") for s in SOURCES}
        with Session(db) as session, session.begin():
            # Owning the lock proves no previous compliant writer remains active.
            session.execute(update(Run).where(Run.status == "running").values(status="interrupted"))
            session.add(Run(id=ident, started=now(), mode=mode, status="running", details=details))

        def elapsed():
            return round((time.monotonic() - started) * 1000)

        try:
            if mode == "live":
                bundles = []
                with httpx.Client(timeout=35, follow_redirects=True) as client:
                    for name, loader in LOADERS.items():
                        item = details[name]
                        item.update(status="fetching")
                        record(db, ident, details=details)
                        tick = time.monotonic()
                        retry_count.set(0)
                        try:
                            b = loader(client)
                            if b.source != name:
                                raise ValueError("Unexpected source")
                            bundles.append(b)
                            item.update(status="validated", **stats(b))
                        except Exception:
                            item.update(status="failed")
                            raise
                        finally:
                            item.update(
                                retries=retry_count.get(),
                                duration_ms=round(1000 * (time.monotonic() - tick)),
                            )
            elif mode == "snapshot":
                bundles = read_snapshot()
            elif mode == "restore":
                bundles = restore(db, digest)
            if sorted(b.source for b in bundles) != sorted(SOURCES):
                raise ValueError("Incomplete vintage")
            for b in bundles:
                details[b.source].update(status="validated", **stats(b))
            with Session(db) as session, session.begin():
                active = series(session)
                # Stage replacement inside the transaction. Duplicate PKs fail here.
                replace(session, bundles)
                validated = adapter.validate_python(adapter.dump_python(bundles))
                failures = problems(unpack(validated), None if mode == "restore" else active)
                if failures:
                    for source, reasons in failures.items():
                        details[source].update(status="failed", issues=reasons)
                    raise ValueError("Unusable source coverage")
                digest = archive(session, validated)
                session.merge(Active(id=1, digest=digest))
                session.execute(
                    update(Run)
                    .where(Run.id == ident)
                    .values(
                        status="success", details=details, vintage=digest, duration_ms=elapsed()
                    )
                )
        except Exception as exc:
            for item in details.values():
                if item["status"] == "pending":
                    item.update(status="skipped")
            record(
                db,
                ident,
                status="failed",
                duration_ms=elapsed(),
                details=details,
                error=type(exc).__name__,
            )
            log("pipeline_failed", run=ident, error=type(exc).__name__)
            raise
        log(
            "loaded",
            run=ident,
            vintage=digest,
            ms=elapsed(),
            rows=sum(len(b.rows) for b in bundles),
        )
        if save:
            temp = Path(str(SNAPSHOT) + "." + ident + ".tmp")
            try:
                temp.write_bytes(gzip.compress(adapter.dump_json(bundles), mtime=0))
                os.replace(temp, SNAPSHOT)
            except OSError:
                record(db, ident, error="SnapshotWriteError")
                raise
            finally:
                temp.unlink(missing_ok=True)
        return digest
