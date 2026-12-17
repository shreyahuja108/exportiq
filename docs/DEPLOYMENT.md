# Local and private operation

## Developer workstation

Use Python 3.14, Node 22.22, npm and Bash on a Unix workstation. File-backed SQLite locking uses fcntl. Run from the repository root.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci --prefix frontend
scripts/dev.sh
```

Visit http://127.0.0.1:5173 and http://127.0.0.1:8000/docs. The API migrates the schema and seeds an empty database unless AUTO_SEED=false. The default database is data/exportiq.db. Use API_PORT and WEB_PORT to change the ports. Stop with Ctrl+C. See [backup and upgrade](DATA_ENGINEERING.md) before using a preexisting database.

## Private Compose stack

Use Compose v2 with service completion dependencies and a Docker daemon. Store POSTGRES_PASSWORD and READER_PASSWORD in a private ignored .env or a protected environment. For a new local volume the following generates two independent values in the current shell. Preserve them privately across restarts. A previous V1 volume requires its original POSTGRES_PASSWORD. READER_PASSWORD must differ and have at least 24 characters.

```bash
export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
export READER_PASSWORD="$(openssl rand -hex 32)"
docker compose up --build --wait
.venv/bin/python scripts/smoke.py http://127.0.0.1:8080
WEB_PORT=8080 npm --prefix frontend test
docker compose run --rm bootstrap python -m pipelines.ingest
docker compose down
```

PostgreSQL 17 has no published port. The one-shot bootstrap job initializes the database, creates or rotates exportiq_reader on this dedicated cluster and grants read access. The API starts only after bootstrap completes. It runs without schema initialization or admin credentials and uses a read-only root filesystem. The unprivileged Nginx frontend binds to loopback port 8080. API port 8000 is also loopback. Run ingestion through the bootstrap service. The offline snapshot inside a disposable container will not update the repository. Keep the named PostgreSQL volume and make independent backups.

## Existing database and verification

For a managed private database use a postgresql+psycopg SQLAlchemy DATABASE_URL. Migrate and load sources with a writer. Grant the API role SELECT on observations, batches, active_vintage and pipeline_runs plus EXECUTE on public.exportiq_archive(text), then launch it with its own URL and INIT_SCHEMA=false. This disables both migration and auto-seed. Do not run the Compose role provisioning script on a shared cluster.

Check /api/live, /api/health, /api/ready, /api/pipeline and [the HTTP script](../scripts/smoke.py). The full smoke script targets private mode. CI checks Python, regression tests, reproducible model scores, static analysis, the frontend bundle, dependency and secret scans, then Compose and Playwright. Browser binaries require `cd frontend && npx playwright install chromium --only-shell` once. Local verification did not run the container stack or remote CI. See [security requirements](SECURITY.md) before considering any shared deployment.

## Isolated V3 verification

Activate the project virtual environment. Install the Playwright browser once as described above. From the repository root, with the PostgreSQL 17 tools installed, run the following.

```bash
mkdir -p .local
DATABASE_URL="sqlite:///$PWD/.local/check-$$.db" scripts/integration.sh
export PGBIN="$(pg_config --bindir)"
scripts/local_postgres.sh test
scripts/local_postgres.sh browser
```

Each PostgreSQL command initializes a new private workspace cluster and stops it on exit. The test path uses the owner on an empty cluster for schema exercises. The browser path provisions and authenticates a restricted SCRAM reader. PostgreSQL listens only on the workspace socket. The database directories remain under ignored .local for review. Never point TEST_POSTGRES_URL at an existing application cluster. Set BENCHMARK=1 for first-request and repeated HTTP timings. API_PORT and WEB_PORT default to 8213 and 5213 in the verification launcher. The Compose API health check now uses /api/ready. Use /api/live only for process liveness and /api/health for connectivity.
