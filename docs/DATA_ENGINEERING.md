# Vintages, refreshes and recovery

## Upgrade and run

Back up existing data before upgrading. For SQLite stop the old writer and API before copying the database with a SQLite-aware backup tool. For PostgreSQL take a consistent database dump. The default local application upgrades on startup. To run the upgrade explicitly use `.venv/bin/python -m pipelines.ingest --migrate`.

Version 2 is an additive migration in pipelines/runner.py. It keeps observations and batches intact, creates schema_versions, pipeline_runs and vintages, indexes start time and installs database triggers against updates or deletes of archive rows. An existing V1 data set becomes a validated archive with a migration entry before replacement. The ledger is written after success. Repeated migration checks are safe. A schema change beyond V2 needs another explicit migration. No automated downgrade is implemented.

| Operation from repository root | Result |
|---|---|
| `.venv/bin/python -m pipelines.ingest` | Fetch three publishers and activate a new vintage on success |
| `.venv/bin/python -m pipelines.ingest --snapshot` | Validate and activate the checked-in snapshot |
| `.venv/bin/python -m pipelines.ingest --restore DIGEST` | Read the full SHA-256 from Pipeline monitor, verify the archived bytes and restore the original collection dates |
| `.venv/bin/python -m pipelines.ingest --save` | Live ingestion followed by atomic replacement of the local offline snapshot. Review data, evaluation files and dates before sharing changes |

## Transaction boundaries

1. The writer holds a nonblocking OS file lock beside a file-backed SQLite database on Unix, or a PostgreSQL transaction advisory lock on a dedicated connection. A competing invocation exits before fetching. The OS or database releases the lock on process termination. All writers must use this protocol. SQLite memory databases are test-only. PostgreSQL needs a second connection for work.
2. After acquiring the lock, mark orphaned running entries interrupted. Create a run with pending source states. Live adapters have HTTP timeouts of 35 seconds per operation with up to two retries for transport errors, 429 or server errors. A context-local counter captures attempts across provider requests. Individual source states become fetching, validated, failed or skipped. Offline runs have no network timing or retries.
3. Pydantic enforces period, market, metric, finite values, sign and complete series identities. Equal duplicates count once, inconsistent ones fail. Explicit nulls are counted and skipped. Counts cannot reveal every missing publisher period. See [adapter implementation](../pipelines/sources.py).
4. Sort bundles by source and points by key. SHA-256 covers serialized normalized observations, request provenance, quality counts and timestamps. Store compressed bytes keyed by that digest. A repeated identical snapshot reuses its archive. A new collection timestamp intentionally identifies a new vintage even if values are unchanged. Execution history always records the attempt.
5. Archive insertion, active-set replacement and successful run status commit together. Readers see complete committed rows. On error roll back and record the exception class in a separate transaction. Database outages can prevent recording the failure. Source validation success alone does not establish activation. Run duration in milliseconds is sampled before commit and excludes lock acquisition, schema upgrade and optional file export.
6. Snapshot export writes a temporary sibling and replaces the file after the database commit. A file error is recorded as SnapshotWriteError on the successful database run. Database and filesystem do not form one atomic transaction. Restore the intended vintage explicitly if needed.

## Monitor and operate

The UI shows the latest 20 runs. The API supports pagination. Collection-age warnings use full UTC days since ingestion and review thresholds of 7 days for FX, 45 for trade and 365 for annual data. Future collection timestamps are also flagged. Check the latest observation period separately because fresh collection can return an old release. The UI refresh button requests the monitor again. Reload other views after ingestion.

For a private operator-managed scheduler, a sample weekly cron entry follows. Replace the absolute path, confirm the scheduler timezone and supply secrets through the protected runtime environment. The example runs Monday at 06:15 local scheduler time. No job was installed.

```cron
15 6 * * 1 cd /path/to/exportiq && .venv/bin/python -m pipelines.ingest
```

On failure inspect the latest run and source status, confirm upstream availability and units, then retry the command. If the writer was interrupted, a later run marks it as such. A missing log row can mean contention or an unreachable database. Never delete the lock file to force entry. Archive compression is suitable for small volumes. Monitor storage, back up outside the application and plan retention before long-running use. Trigger protections cannot withstand a database administrator changing schema or truncating tables.
