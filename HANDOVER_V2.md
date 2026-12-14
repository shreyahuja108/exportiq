# ExportIQ V2 handover

**14 December 2026 · development/v2 · Local educational application**

The implementation remains in the working tree on development/v2. Main and Git history were untouched. No publication, public deployment, scheduled jobs, provider purchases or paid model calls were made. The original database and bundled snapshot were left in place. Verification used separate databases under the ignored workspace directory .local.

## Start here

From the repository root on a Unix workstation with Python 3.14 and Node 22.22, an existing installation needs the updated Python lock. The npm installation step is for a clean checkout.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci --prefix frontend
scripts/dev.sh
```

Open [the dashboard](http://127.0.0.1:5173) or [the API](http://127.0.0.1:8000/docs). Use `API_PORT=8100 WEB_PORT=5174 scripts/dev.sh` if the defaults are occupied. Stop with Ctrl+C. Back up existing V1 data before the first V2 startup. The default startup performs an additive migration and archives active V1 observations. Empty databases load the bundled evidence.

Try Trade forecasting for US exports at six months. Compare the selected baseline with smoothing on the test year. Adjust the anomaly thresholds. Open Currency stress, set one hedge to 100% and compare net changes. Use Explain to send the example to Market analyst. Change the proposed allocations in Diversification and check the 100% constraint. Pipeline monitor shows source ages and execution history.

## Verified starting point and changes

V1 contained three public adapters, 8,959 bundled observations, 12 markets, ten GET endpoints and six pages. Before changes, 52 Python tests, all ten HTTP checks against PostgreSQL and five Chromium workflows passed. The former test that required exactly ten routes now checks the presence of each original path so additions cannot mask a removed route.

V2 retains those workflows and adds six views and seven HTTP paths, for **12 dashboard pages and 17 endpoints**.

- Forecasting and evaluation share a view with observed data, forecast paths, interval bands, measured coverage, a table and four models. Both trade directions and all three horizons are available.
- Historical diagnostics provide rolling median and MAD scores, Isolation Forest, adjustable thresholds and per-month explanations.
- The two simulators compare hypothetical CAD exposures, hedges, allocation concentration, weighted indicators and demand shocks. Both pass scenario inputs to the analyst in memory.
- The analyst maps questions to controlled, dated evidence. An optional private provider can rank evidence IDs. The web default is deterministic. The original printable reports remain independent.
- SQLAlchemy retains the V1 active tables. An exclusive CLI writer adds versioned schema initialization, immutable compressed vintages, restoration by digest, transactional activation and a recent-run monitor. [Data engineering](docs/DATA_ENGINEERING.md) covers scheduling and failure recovery.
- The API now includes readiness, structured trace and timing headers, validation, size and rate controls, and a restricted demonstration mode. The Compose bootstrap job prepares a limited PostgreSQL reader role. [System design](docs/SYSTEM_DESIGN.md) includes the architecture, formulas and measured timings.

## Evidence and model results

A live refresh into isolated SQLite loaded 4,004 Statistics Canada rows, 4,380 Bank of Canada rows and 575 World Bank rows. There was one explicit World Bank gap, zero duplicates and zero retries in that run. Stored run duration was 1,293 ms. The offline artifact was not refreshed. Repeated migration and snapshot activation reused the original vintage digest on PostgreSQL.

The evaluation used the bundled January 2014 through October 2026 monthly trade series. It covered **72 combinations and 288 model evaluations**. Twenty-four expanding validation origins selected the lowest MAE before the November 2025 through October 2026 test year. The selected method won against seasonal naive on test MAE 60 times, tied once and lost 11 times.

| Strategy | Times selected | Mean test MAE, CAD M | Mean test RMSE, CAD M | Mean test MAPE |
|---|---:|---:|---:|---:|
| Seasonal naive | 1 | 876.74 | 988.70 | 21.08% |
| Exponential smoothing | 51 | 502.14 | 620.15 | 15.39% |
| Seasonal ARIMA | 1 | 764.50 | 903.09 | 18.69% |
| Lag ridge | 19 | 576.04 | 686.68 | 18.17% |
| Validation selection across tasks | 72 | 590.93 | 696.86 | 16.13% |

Each model row averages all tasks, including the ones where another method was selected. Fixed smoothing outperformed the selection strategy in aggregate on this test year. No retuning on test outcomes was performed.

**Nominal 90% prediction intervals achieved just 67.81% mean test coverage.** These bands underestimate uncertainty in many series. There was only one full 12-month test path per series. Historical evaluation uses revised values in a single vintage. Projections are experimental and do not constitute financial advice or validated commercial predictions.

Default diagnostics flagged 100 of 1,416 eligible export months and 100 of 1,416 import months across markets. No labelled accuracy is available. See [methodology](docs/ML_METHODOLOGY.md), [evaluation and reproduction](docs/MODEL_EVALUATION.md), [forecast CSV](docs/evaluation.csv) and [diagnostic CSV](docs/diagnostics.csv).

## Actual checks

| Check | Outcome |
|---|---|
| Incremental Pytest | 52 before changes, then 61, 65, 75, 78, 86, 88, 89 and finally **90 passed** |
| Clean production Python environment | Installed backend/requirements.txt, pip check passed and the final APIs used this environment |
| SQLite, live refresh | All 17 HTTP checks and ten Chromium workflows passed |
| PostgreSQL 17.12, private Unix socket with reader role | All 17 HTTP checks and ten Chromium workflows passed. Verified observation read access, no observation insert privilege and no archive payload read grant |
| Database behavior | SQLite upgrade, rollback, repeat loads, archive immutability, restore and writer exclusion tests passed. PostgreSQL V1 migration, digest reuse and advisory lock exclusion exercised locally |
| Models | Ran full evaluation twice with identical forecast CSV output. Ran full historical flag counts. Synthetic fixtures exercised future perturbation, missing months, zero denominators and seasonal resets |
| Code and browser QA | Ruff lint and formatting, ESLint, TypeScript and production Vite build passed. Chromium covered all six V1 pages and six new views including 375 px containment |
| Dependency and secret review | pip check passed. pip-audit on pinned development requirements and npm audit reported no known vulnerabilities. detect-secrets checked tracked and nonignored new project files with zero findings |
| Infrastructure | Compose and GitHub Actions workflow passed schema validation only. No Docker stack, hosted Actions run or external deployment |
| Analyst | Offline and mocked ranking, rejection and timeout paths exercised. Live LLM execution unverified |

Failures corrected included numeric query literals rejecting valid horizons, a recurring January false positive, a negative-zero display on fully hedged flows and browser selectors that matched hidden chart markers or multiple controls. The first diagnostic database query omitted an import and was rerun successfully. The [benchmark](docs/SYSTEM_DESIGN.md#capacity-and-measurement) measured a cold PostgreSQL anomaly request at 1,177.06 ms and subsequent median at 3.33 ms.

### Repeat verification

```bash
.venv/bin/python -m pytest -q
.venv/bin/ruff check backend pipelines scripts tests
.venv/bin/ruff format --check backend pipelines scripts tests
.venv/bin/python -m scripts.evaluate > evaluation.local.csv
diff docs/evaluation.csv evaluation.local.csv
.venv/bin/python -m scripts.diagnostics > diagnostics.local.csv
npm --prefix frontend run lint
npm --prefix frontend run build
# With the private API running
.venv/bin/python scripts/smoke.py
.venv/bin/python scripts/benchmark.py
(cd frontend && npx playwright install chromium --only-shell && npm test)
```

In this workspace Chromium is already under .local/browsers. Use `PLAYWRIGHT_BROWSERS_PATH="$PWD/.local/browsers" npm --prefix frontend test` and supply matching WEB_PORT and API_PORT when using alternate ports. See [security audit commands](docs/SECURITY.md).

## Security, blocked operations and incomplete work

- Docker socket permission was denied and the Compose plugin was absent. A local nonprivileged PostgreSQL 17.12 instance used peer authentication, a workspace Unix socket and no TCP listener. The Compose stack remains unverified. Use [deployment instructions](docs/DEPLOYMENT.md) with an independent READER_PASSWORD of at least 24 characters in addition to POSTGRES_PASSWORD. Run ingestion through the bootstrap job.
- Temporary process cleanup was incomplete. The final paired test servers on 8197 and Vite servers stopped. After closing earlier command sessions, loopback API ports 8192 (V1), 8193, 8195 and 8196 still answered health checks. The private PostgreSQL cluster in .local/v2pg on socket port 55329 was reachable even though pg_ctl could not see the PID from another sandbox namespace. An approval request for scoped process cleanup was rejected with “approval request failed” and no further reason. Review from the owning process environment if services survive session cleanup. Match the workspace, executable and ports before stopping anything. Never signal a PID copied from a different namespace. These temporary checks do not use the default development ports.
- No end-user authentication, distributed throttling, automated retention, external scheduler or public UI variant. Keep the app private. Public demo mode denies calculation POSTs and pipeline access, while navigation can still expose links to those unavailable pages. Database administrators can override trigger protection. Audit tools are heuristic.
- No known blocking defect remains in tested private workflows. Coverage excludes other browser engines, Windows file locking, live provider ranking, real-time release backtests and calibrated commercial risk. Questions use selected market codes and fixed English topics. The optional LLM orders facts only. See [AI architecture](docs/AI_ARCHITECTURE.md).
- Codex assisted implementation, testing, model evaluation and documentation. The [55 interview questions](docs/V2_INTERVIEW_PREP.md) and [résumé bullets](docs/RESUME.md) distinguish completed work from future improvements.

## Recommended next steps

1. Run the private Compose stack and hosted checks in an authorized environment. Test credential rotation, backups and restoration.
2. Collect timestamped future releases, reserve a separate calibration period and evaluate smoothing as a fixed challenger. Prioritize interval coverage and stability across markets.
3. Review flagged events with subject-matter experts before assigning detection labels. Add authentication, TLS, abuse controls and a reduced demonstration UI before considering any wider access.
