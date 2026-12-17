"""One-shot initialization for the dedicated Compose PostgreSQL cluster."""

import os

from psycopg import sql
from sqlalchemy import select

from backend.database import Batch, engine
from pipelines.runner import execute, migrate


def initialize(db):
    migrate(db)
    with db.connect() as conn:
        empty = conn.scalar(select(Batch.source)) is None
    if empty and os.getenv("AUTO_SEED", "true").lower() == "true":
        execute(db, "snapshot")


def provision(db):
    password = os.environ["READER_PASSWORD"]
    if len(password) < 24 or password == os.getenv("POSTGRES_PASSWORD"):
        raise ValueError("Supply a separate random reader password of at least 24 characters")
    initialize(db)
    with db.begin() as conn:
        raw = conn.connection.driver_connection
        if not raw.execute("SELECT 1 FROM pg_roles WHERE rolname='exportiq_reader'").fetchone():
            raw.execute("CREATE ROLE exportiq_reader LOGIN")
        verifier = raw.pgconn.encrypt_password(
            password.encode(), b"exportiq_reader", b"scram-sha-256"
        )
        raw.execute(
            sql.SQL("ALTER ROLE exportiq_reader PASSWORD {}").format(sql.Literal(verifier.decode()))
        )
        raw.execute("GRANT USAGE ON SCHEMA public TO exportiq_reader")
        raw.execute(
            "GRANT SELECT ON batches, observations, pipeline_runs, active_vintage TO exportiq_reader"
        )
        raw.execute("GRANT EXECUTE ON FUNCTION public.exportiq_archive(text) TO exportiq_reader")
        raw.execute("ALTER ROLE exportiq_reader SET default_transaction_read_only TO on")


if __name__ == "__main__":
    try:
        provision(engine)
    except Exception as exc:
        raise SystemExit(
            f"Compose bootstrap failed ({type(exc).__name__}). Check database and reader configuration."
        ) from None
