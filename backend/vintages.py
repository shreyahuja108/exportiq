"""Request-scoped immutable evidence. No restore or activation on the read path."""

import gzip
import hashlib
import zlib

from fastapi import HTTPException
from sqlalchemy import select, text

from backend.coverage import unpack
from backend.database import Batch, Run, Vintage, log


def archived(session, digest):
    from pipelines.ingest import adapter

    if session.bind.dialect.name == "postgresql":
        payload = session.scalar(
            text("SELECT public.exportiq_archive(:digest)"), {"digest": digest}
        )
    else:
        payload = session.scalar(
            select(Vintage.payload).where(
                Vintage.digest == digest,
                Vintage.digest.in_(select(Run.vintage).where(Run.status == "success")),
            )
        )
    if payload is None:
        raise HTTPException(404, "Vintage unavailable. Only collected history can be queried.")
    try:
        raw = gzip.decompress(payload)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError
        return adapter.validate_json(raw)
    except (OSError, ValueError, EOFError, zlib.error) as exc:
        log("archive_rejected", reason="integrity")
        raise HTTPException(503, "Archive integrity check failed") from exc


def select_archive(session, digest):
    bundles = archived(session, digest)
    session.info.update(
        vintage=digest,
        archive=unpack(bundles),
        batches=[
            Batch(
                source=b.source,
                ingested=b.ingested.isoformat(),
                details={
                    "missing": b.missing,
                    "duplicates": b.duplicates,
                    "count": len(b.rows),
                    "urls": b.urls,
                    "latest": max(r.period for r in b.rows),
                },
            )
            for b in bundles
        ],
    )


def batches(db):
    if "batches" in db.info:
        return db.info["batches"]
    return db.scalars(select(Batch).order_by(Batch.source))


def differences(before, after):
    def index(bundles):
        return {(r.market, r.metric, r.period): r.value for b in bundles for r in b.rows}

    a, b = index(before), index(after)
    changed = []
    counts = dict(added=0, removed=0, revised=0, unchanged=0)
    for key in sorted(a.keys() | b.keys()):
        kind = (
            "added"
            if key not in a
            else "removed"
            if key not in b
            else "revised"
            if a[key] != b[key]
            else "unchanged"
        )
        counts[kind] += 1
        if kind != "unchanged":
            market, indicator, period = key
            changed.append(
                dict(
                    market=market,
                    indicator=indicator,
                    period=period,
                    kind=kind,
                    before=a.get(key),
                    after=b.get(key),
                )
            )

    def metadata(bundles):
        return {b.source: b.model_dump(exclude={"rows"}) for b in bundles}

    left, right = metadata(before), metadata(after)
    sources = sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
    return dict(
        counts=counts,
        changes=changed,
        metadata_changed=sources,
        metadata_only=bool(sources and not changed),
    )
