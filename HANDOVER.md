# ExportIQ handover

**14 December 2026 · Working locally · No public deployment**

The verified workflow runs from three live public sources through database storage and calculations to a six-page dashboard and evidence-linked reports. A validated offline snapshot is included. No external account or LLM key is required.

## Open or restart

During this session the launcher was verified on [dashboard port 5174](http://127.0.0.1:5174) and [API documentation port 8100](http://127.0.0.1:8100/docs). An earlier preview occupied the default ports. Preview processes are temporary and can end with the workspace session.

For a clean checkout, run these commands at the repository root with Python 3.14, Node 22.22, npm, Bash and curl available.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci --prefix frontend
scripts/dev.sh
```

For an existing install only run the last command. Defaults are [5173](http://127.0.0.1:5173) for Vite and [8000](http://127.0.0.1:8000/docs) for FastAPI. Use `API_PORT=8100 WEB_PORT=5174 scripts/dev.sh` for the alternate pair. Stop the launcher with Ctrl+C.

Try changing the trade month, switching to a three-year chart and toggling table view. Search for Japan, inspect the yen history and open a report. Select a new currency weight in Risk analysis and verify the changed contributions. Look up the dates in Data & methodology.

## Implemented

- Three live adapters with retry, timeout, typed validation, duplicate checks, source URLs, UTC timestamps and quality counters. Repeated snapshot loads are idempotent. Transaction rollback protects the previous data.
- SQLite startup with automatic initialization and a tested PostgreSQL path. SQLAlchemy handles both. The data refresh CLI stays separate from the read-only web API.
- Ten documented GET routes with Pydantic response contracts, input constraints, structured request logs and errors.
- Six responsive React pages with local fonts and flags, charts, keyboard-accessible data tables, market search, historical trade periods, sorting, CSV download, comparison, sensitivity controls and printable reports.
- GDP and inflation trends, population, market size, FX rates and annualized volatility, export growth, concentration and transparent risk and opportunity scores. Risk is illustrative and has no validated financial rating or predictive interpretation.
- Deterministic report generation from observed values and derived figures. Section and citation checks reject malformed briefs. No optional LLM provider was added.
- Dependency locks, environment example, Dockerfiles, Compose, CI, browser tests, a [technical guide](docs/TECHNICAL_GUIDE.md), [41 interview questions with answers](docs/INTERVIEW_PREP.md) and [three résumé bullets](docs/RESUME.md).

## Data actually collected

The bundled vintage was fetched on December 14 UTC. The ingestion log recorded 8,959 normalized observations and zero duplicate records. One World Bank value was missing. The US inflation series therefore displays 2024 while other US annual metrics display 2025.

| Source | Rows | Latest observation | Scope |
|---|---:|---|---|
| Statistics Canada | 4,004 | October 2026 | Monthly merchandise exports and imports for 12 partners and all countries |
| Bank of Canada | 4,380 | December 11, 2026 | Daily CAD quotes mapped to 12 markets |
| World Bank | 575 | 2025 | Real growth, inflation, GDP and population |

[Source and snapshot details](data/README.md) include provider links. The Comtrade preview was investigated for product detail and remains a future integration.

To fetch a new vintage run `.venv/bin/python -m pipelines.ingest`. To replace the offline artifact as well, add `--save`. To restore the bundled vintage instead use `--snapshot`. These commands replace the active observation sets. Run one at a time and reload the page after success. The UI has no automatic refresh schedule.

## Actual verification results

| Check | Observed result |
|---|---|
| Live ingestion into SQLite | Succeeded for all three providers. A World Bank population request timed out once and recovered on retry |
| Pytest | 52 passed, including malformed payloads, missing evidence, weights, API errors, repeated startup, deduplication and rollback |
| HTTP smoke | All ten routes passed on SQLite and PostgreSQL 17.12 |
| Playwright Chromium | Five workflows passed on SQLite and again on PostgreSQL. The suite includes mobile layout and simulated empty and error responses |
| Clean install | Pinned development dependencies and npm ci rebuilt successfully. The production Python lock also passed pip check, fresh SQLite startup, HTTP and browser tests |
| Static checks | Ruff check and format check, ESLint, TypeScript and Vite build passed |
| Dependency review | pip check found no conflicts. pip-audit on pinned development requirements and npm audit returned no known vulnerabilities |
| Secret review | detect-secrets reported zero findings on project files included by Git, including nonignored new files. This is a heuristic check |
| Infrastructure | Compose and GitHub Actions YAML passed schema validation. Neither the container stack nor a hosted Actions run was executed |

### Repeat checks

Run from the root, with a running default API for smoke and browser tests. The Playwright configuration can start Vite if necessary.

```bash
.venv/bin/python -m pytest -q
.venv/bin/ruff check backend pipelines scripts tests
.venv/bin/ruff format --check backend pipelines scripts tests
.venv/bin/python -m pip check
.venv/bin/python scripts/smoke.py
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend audit
(cd frontend && npx playwright install chromium --only-shell && npm test)
```

The current sandbox stores the Chromium download under the ignored project-local directory .local/browsers. For the existing alternate-port preview, the corresponding checks are below.

```bash
.venv/bin/python scripts/smoke.py http://127.0.0.1:5174
PLAYWRIGHT_BROWSERS_PATH="$PWD/.local/browsers" WEB_PORT=5174 API_PORT=8100 npm --prefix frontend test
```

Security tools can use an isolated environment.

```bash
python3 -m venv .local/audit
.local/audit/bin/python -m pip install pip-audit detect-secrets
.local/audit/bin/pip-audit --disable-pip --no-deps -r requirements-dev.txt
PATH="$PWD/.local/audit/bin:$PATH" scripts/scan.sh
```

## Blocked operations and limitations

- Docker socket access was denied and the Compose CLI plugin was unavailable. No privileges or system settings were changed. PostgreSQL was exercised separately using a temporary nonprivileged instance in the project workspace, with peer authentication on a private Unix socket and TCP disabled. The verification instance was stopped.
- The initial default API port remained occupied during a restart. The alternate port pair above was used for launcher verification. The two preview processes may occupy local ports until session cleanup.
- No known blocking defect remained in the tested workflows. Browser coverage is Chromium only. Print dialog output, container networking, other browser engines and remote CI remain unverified.
- Coverage is limited to the selected partners. HHI measures the tracked subset. Trade values are nominal merchandise amounts. The month selector does not rewind FX or macro evidence. Source revisions replace earlier vintages and gaps may span multiple days.
- There is no model training, default prediction, sector-level analysis, shared-user authorization, migration framework or background scheduler. The application is designed for private educational use.

## Deployment requirements and next steps

1. On a Docker-enabled machine, follow the [private Compose instructions](README.md#private-deployment-and-security) with a persistent private database password and available ports 8000 and 8080. Run the HTTP and browser checks against the stack.
2. Before shared use, add authentication, TLS, least-privilege database roles, migrations, backups and monitoring. Keep the repository and services private unless publication is explicitly authorized.
3. For analytical improvements, store immutable vintages, detect calendar gaps and add product-level trade. Evaluate the illustrative indicators against a defined outcome before considering predictive use.
