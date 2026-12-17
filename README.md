# ExportIQ

**ExportIQ helps Canadian exporters compare markets, stress-test currency exposure and trace each reported result back to dated public evidence.**

[![ExportIQ checks](https://github.com/shreyahuja108/exportiq/actions/workflows/ci.yml/badge.svg?branch=development%2Fv3)](https://github.com/shreyahuja108/exportiq/actions/workflows/ci.yml) **[V3.0.0](frontend/package.json)** · Independent research prototype · No affiliation with Export Development Canada (EDC)

[Preview](#application-preview) · [Quick start](#getting-started) · [Architecture](#architecture) · [Forecast results](#forecasting-and-evaluation) · [Verification](#engineering-quality-and-verification) · [Documentation](#documentation-index)

## Executive summary

An export team comparing destinations may see rising sales, volatile exchange rates and annual growth figures published months apart. A ranking can change simply because one market has newer data. Later revisions can make the original decision difficult to reconstruct.

ExportIQ brings Canadian merchandise trade, currency quotes and economic indicators into one workspace. Analysts can align dates, inspect what drives a ranking and revisit the exact collection of data used for a report. Exporters and export-finance students can explore hypothetical exposures without placing trades or submitting customer records.

## Key capabilities

| Decision | What the application supports |
|---|---|
| Where is trade changing? | Explore exports and imports, compare international markets on common dates and examine concentration across destinations. |
| How robust is a conclusion? | Change risk weights, inspect rank movements, stress CAD cash flows and compare proposed export allocations. |
| What merits investigation? | Compare forecasts with fixed baselines, inspect historical errors and investigate months flagged by statistical or machine-learning detectors. |
| Can someone check the analysis? | Ask a constrained market analyst, inspect verified claims and citations, print evidence-linked reports, monitor ingestion and compare archived collections for revisions. |

## Application preview

The [12 dashboard views](frontend/src/main.tsx) share market and vintage controls. These Chromium captures use the bundled institutional snapshot at 1440 × 1050. Select an image for full size.

[![Executive overview of Canadian trade and partner markets](docs/screenshots/overview.png)](docs/screenshots/overview.png)

| Market comparison | Trade forecasting |
|---|---|
| [![Market indicators and date controls](docs/screenshots/compare.png)](docs/screenshots/compare.png) | [![Experimental forecast and historical uncertainty](docs/screenshots/forecast.png)](docs/screenshots/forecast.png) |
| **Risk analysis and weights** | **Market analyst** |
| [![Risk components and adjustable assumptions](docs/screenshots/risk.png)](docs/screenshots/risk.png) | [![GDP and inflation question with dated evidence](docs/screenshots/analyst.png)](docs/screenshots/analyst.png) |

[Pipeline monitor and vintage comparison](docs/screenshots/pipeline.png) shows the only bundled archive compared with itself. The expected result is zero revisions. Pipeline status always describes live operations.

## Architecture

```mermaid
flowchart TD
  S["Statistics Canada · Bank of Canada · World Bank"] --> A["HTTP source adapters"]
  A --> V["Schema, duplicate and historical coverage checks"]
  B["Bundled snapshot"] --> V
  V --> W["Single writer · transactional activation"]
  W --> D[("Active observations and vintage pointer")]
  W --> H[("Immutable compressed archives")]
  D --> R["Resolve one dataset per request"]
  H --> C["Verify SHA-256"] --> R
  R --> T["Trade and market analytics"]
  R --> F["Forecasts and anomaly diagnostics"]
  R --> K["Risk and scenario calculations"]
  T --> E["Typed claims and deterministic verification"]
  F --> E
  K --> E
  E -.-> L["Optional LLM fact ranking"]
  L -.-> P["Controlled rendering"]
  E --> P
  P --> API["FastAPI"]
  T --> API
  F --> API
  K --> API
  API --> UI["React dashboard"]
```

A single writer serializes refreshes. FastAPI reads a consistent active dataset or decompresses a verified archive for historical analysis. This keeps replay independent of the current database contents at the cost of decompression per archived request. Offline experiments share analytical code with the API and write no model state into the serving database.

## Data engineering

The [snapshot](data/README.md) collected **14 December 2026 UTC** contains **8,959 observations** across 12 partner markets plus published Canadian trade totals. Collection time and observation period answer different questions.

| Publisher | Frequency and observed span | Series | Rows |
|---|---|---|---:|
| Statistics Canada, table 12-10-0011-01 | Monthly, Jan 2014–Oct 2026 | Seasonally adjusted merchandise exports and imports, balance of payments basis, CAD millions | 4,004 |
| Bank of Canada, Valet | Daily quotes, 25 Jun 2025–11 Dec 2026 | CAD per foreign currency unit, including shared euro quotes mapped to three markets | 4,380 |
| World Bank, World Development Indicators | Annual, 2014–2025 | GDP, GDP growth, inflation and population | 575 |

US inflation for 2025 is absent. The latest available value in this collection is from 2024. No forward filling is applied.

1. [Adapters](pipelines/sources.py) bound request time and retry transient failures. Validation checks identities, periods, signs and finite values. Equal duplicates collapse, conflicting duplicates fail and explicit nulls are counted and skipped.
2. [Coverage checks](backend/coverage.py) require 96 consecutive months per trade series and 96 common national months, five annual values per indicator and 61 FX quotes per market. Ordinary refreshes reject lost history except a forward-moving FX window that preserves sample size. Readiness uses the same coverage rules.
3. [Activation](pipelines/runner.py) commits archive insertion, active rows, the vintage pointer and successful run status together. A failed refresh leaves the previous dataset available. Identical bundles reuse an archive while each attempt has a run record.
4. Schema v3 adds the active pointer to the run and archive history. SQLite uses a file lock for writers and PostgreSQL uses an advisory lock. Triggers guard archive rows. The PostgreSQL reader accesses successful archives through a restricted function. [Back up before migration](docs/DATA_ENGINEERING.md).

A **vintage** identifies normalized data and provenance, including collection timestamps. Its SHA-256 covers canonical uncompressed content. A later collection can have a different digest with identical economic values. [Revision comparison](backend/vintages.py) classifies market, metric and period keys as added, removed, revised or unchanged. A [synthetic replay test](tests/test_replay.py) changes one export value and leaves 8,958 unchanged. Only one genuine collection ships here, so there is no observed institutional revision history.

## Forecasting and evaluation

Each task combines one market, one flow and a 3, 6 or 12 month horizon. Models train on expanding chronological prefixes. The selector takes the lowest validation mean absolute error (MAE) and freezes the choice before evaluation. Both permanent baselines remain visible even when another model wins selection.

| Candidate | Forecast rule |
|---|---|
| Seasonal naive | Repeat the same month one year earlier. |
| Exponential smoothing | Fit the smoothing rate on training errors and project the final level. Fixed means always choosing this model family. |
| Seasonal ARIMA | Fit an autoregression to annual differences using a restricted SARIMA(1,0,0)(0,1,0)₁₂ specification. |
| Lag ridge regression | Predict recursively from standardized lags of 1, 2, 3, 6 and 12 months with an L2 penalty. |

**Dashboard (V2 method).** The [serving forecaster](backend/forecast.py) reuses 24 validation origins for model selection and lead-specific 90th-percentile absolute error bands. It evaluates on the last year, then refits for the forward path.

**V3 experiment.** [Offline evaluation](scripts/origins.py) separates 24 selection origins, 24 calibration origins and the evaluation targets. Calibration scales absolute errors by training-only seasonal differences and rescales them at the forecast origin. Neither inspected holdout was used to promote a replacement dashboard rule.

Equal-weight means across **72 tasks per block** follow. MAE is in CAD millions, lower is better. Coverage measures realized values inside the selected model's historical bands.

| Method and evaluation end | Selected MAE | Fixed smoothing MAE | Seasonal naive MAE | Coverage vs 90% target |
|---|---:|---:|---:|---:|
| [Dashboard, Oct 2026](docs/evaluation.csv) | 590.93 | 502.14 | 876.74 | 67.81% |
| [V3, Oct 2025](docs/statistics_v3.csv) | 478.97 | 468.11 | 532.53 | 84.86% |
| [V3, Oct 2026](docs/statistics_v3.csv) | 516.48 | 502.14 | 876.74 | 71.38% |

**Fixed smoothing outperformed the experimental selector on mean MAE in both blocks.** The dashboard selector beat seasonal naive on 60 tasks, tied on one and lost on 11. Those counts describe relative error across tasks. They do not measure forecast accuracy as a percentage.

MAE averages absolute errors. RMSE takes the square root of mean squared errors, emphasizing large misses. MAPE averages absolute percentage errors and is unavailable with zero actuals. MASE and RMSSE scale absolute and squared errors respectively against training-period seasonal differences, with the square root applied after averaging for RMSSE. Undefined scales yield unavailable metrics.

Each [V2](docs/origins_v2.csv.gz) and [V3](docs/origins_v3.csv.gz) ledger records the training window, forecast origin, lead, target, vintage, prediction, actual, signed error and evaluation bounds. Paths overlap and the annual horizon has only one complete evaluation origin per block. All bands undercovered on average. Release lags are unknown. **Prospective performance remains unestablished.** The [prospective protocol](docs/ML_METHODOLOGY.md#prospective-protocol-no-results-yet) freezes choices before new releases, saves forecasts before targets arrive and scores first releases separately from revisions over 24 origins plus 12 months of follow-up.

## Anomaly detection

[Diagnostics](backend/anomalies.py) compare annual changes with a trailing median using median absolute deviation (MAD). Isolation Forest scores unusual pairs of annual changes and their month-to-month shifts. Both use prior observations. Flags identify months to investigate without assigning causes.

The [synthetic benchmark](docs/injections.csv) covers 18 paths and 72 eligible events. MAD detected **44**, Isolation Forest **8**, and their union **44**. Every forest hit was already caught by MAD. The forest added no event detections and eight additional quiet-month alerts. Together they flagged 118 of 1,152 quiet months. Shock echoes can fall outside injected windows, so quiet alerts measure review burden. Real-world false-positive rates remain unknown.

## Trustworthy AI architecture

```mermaid
flowchart LR
  Q["Question and selected markets"] --> I{"Supported intent?"}
  I -->|No| A["Abstain"]
  I -->|Yes| D["Canonical dated evidence"]
  D --> T["Typed analytical claims"]
  T --> V{"Recompute and verify"}
  V -->|Invalid| W["Withhold item"]
  V -->|Valid| F["Verified facts"]
  F --> R["Local wording and citations"]
  F -.-> L["Optional ID ranking"]
  L -->|Valid order or local fallback| R
```

The [intent resolver](backend/intent.py) checks geography, indicator, flow, period and horizon against a narrow English grammar. Try **Compare GDP and inflation** with two markets selected. Use dated reports for historical questions.

The [verifier](backend/claims.py) reconstructs claims from the request and vintage, checking entity, date, unrounded value, unit, direction, comparison period, method and citation IDs. Forecasts also bind model and horizon. [Report validation](backend/schemas.py) recalculates serialized inputs and regenerates controlled prose so a genuine citation cannot justify arbitrary wording.

The optional provider receives public facts and topic IDs. Its only accepted output is a permutation of known fact IDs. It cannot author claims, query the database or receive raw questions or private scenarios. Invalid responses and timeouts retain local ordering.

In [49 controlled semantic cases](tests/test_semantics.py), both direct verification and serialized report validation rejected all 12 single-field mutations per path. All 21 unsupported prompts abstained without evidence. These fixtures cannot rule out misunderstood questions, incorrect source data or shared calculation errors.

## Explainable decision intelligence

- **Risk.** [Component scores](backend/analytics.py) are clipped to 0–100. For percentage inputs, growth contributes `50 − 10g`, inflation `10 × abs(i)` and FX volatility `4v`. Volatility is the sample standard deviation of 60 daily log returns multiplied by √252 and expressed as a percentage. Default weights are 30/35/35. Available components split the effective weight in proportion to their configured weights.
- **Sensitivity.** Compare custom weights with defaults and three 60/20/20 emphasis cases. Higher risk ranks first and ties share rank. Common-period mode aligns annual and FX inputs across markets. A specified trade month overrides the trade date choice.
- **Concentration.** National shares use published Canadian totals. The tracked-market Herfindahl–Hirschman Index (HHI) uses `10,000 × sum(squared fractional shares)` within tracked exports. Compare current and proposed allocations using concentration and weighted destination shocks.
- **Currency stress.** For fractional CAD appreciation `a`, the quote factor is `1 / (1 + a)`. Apply the proportional change to exposed, unhedged revenues and costs and subtract cost changes from revenue changes. [Scenarios](backend/scenarios.py) assume fixed flows and a perfect costless hedge.

These illustrative indicators have no validated credit-rating, loss-prediction or investment-advice interpretation.

## Engineering quality and verification

[Hosted run #7](https://github.com/shreyahuja108/exportiq/actions/runs/49973265295) passed on 17 December 2026 at [98d8c85](https://github.com/shreyahuja108/exportiq/commit/98d8c85bdf8e5fef6da3886130917d24f9fb7b25). The [workflow](.github/workflows/ci.yml) and [job log](https://github.com/shreyahuja108/exportiq/actions/runs/49973265295/job/154036432978) supersede pre-correction counts in the handover.

| Check | Verified outcome |
|---|---|
| Python | 178 passed locally and hosted. Local run emitted one SQLite connection ResourceWarning. |
| Included subsets | 49 semantic cases, 58 including analyst tests, and 23 [numerical comparator cases](tests/test_compare_origins.py). These counts overlap the full suite. |
| SQLite and PostgreSQL 17 | All 20 endpoint checks and 18 Chromium workflows passed on each. Separate PostgreSQL replay and migration run passed three tests. |
| Code and build | Ruff lint and formatting, pip check, ESLint, TypeScript and Vite production build passed. |
| Security | Hosted pip-audit and npm audit reported no known vulnerabilities. Secret scan reported zero findings. Results apply to the scanned inputs at run time. |
| Artifact regeneration | Passed for both ledgers and all four analytical CSVs. |

### Numerical reproducibility

Floating-point linear algebra can round intermediate results differently across environments. [The correction](scripts/compare_origins.py) requires exact schema, ordering, row identities, observations and selection flags. It rejects duplicates, nonfinite numbers and misplaced bounds. Only derived numeric fields permit relative tolerance `2e-15`, with absolute tolerance `5e-11` near zero except for scale fields, which have no absolute allowance. Squared errors are compared after taking square roots to apply the residual tolerance in original units.

Aggregate CSV comparisons remain byte-exact. Archived institutional content must match its SHA-256 exactly. Numerical tolerances never apply to archive integrity.

## Technology stack

| Area | Implementation |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, Recharts |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Data engineering | HTTPX, pandas, SQLAlchemy, gzip, SHA-256 |
| Databases | SQLite, PostgreSQL via psycopg |
| Statistics and ML | Python statistics, NumPy, scikit-learn Isolation Forest |
| Applied AI | Rule-based intent parsing, typed evidence, optional chat-completions ranking adapter |
| Testing | pytest, Playwright Chromium, HTTP smoke checks |
| Development and CI | Bash, Ruff, ESLint, Docker Compose, nginx, GitHub Actions |

## Getting started

Use a Unix-like shell with Git, Python 3.14 and venv, Node.js 22.22, npm, Bash and curl. Repository access may be required. From a new checkout, use the V3 branch and run subsequent commands from the repository root.

```bash
git clone --branch development/v3 https://github.com/shreyahuja108/exportiq.git
cd exportiq
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
scripts/dev.sh
```

**SQLite** was verified locally using the launcher with an isolated database and loopback ports. Defaults open the [dashboard](http://127.0.0.1:5173) and [FastAPI docs](http://127.0.0.1:8000/docs). First startup initializes `data/exportiq.db` and seeds an empty database from the snapshot. After dependency installation, no network data fetch or key is required. Stop with Ctrl+C.

For overrides, copy [.env.example](.env.example) to a private `.env` and set `DATABASE_URL` if needed. Keep `AUTO_SEED=true` and `INIT_SCHEMA=true` for a new local SQLite database. To refresh from publishers run `python -m pipelines.ingest`. To activate the bundled snapshot in a fresh database use `python -m pipelines.ingest --snapshot`. Both are writer operations. Use archive queries for read-only replay.

**PostgreSQL via Docker Compose** passed hosted CI. With Docker Compose and OpenSSL available, use a fresh project volume and keep the generated credentials private and stable for that volume. In a clean checkout without an existing `.env` run

```bash
(umask 077
 test ! -e .env || exit 1
 printf 'POSTGRES_PASSWORD=%s\nREADER_PASSWORD=%s\n' \
   "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env
)
docker compose up --build --wait
```

Open [the private Compose UI](http://127.0.0.1:8080). The bootstrap service provisions the database and the API uses a restricted reader. Stop with `docker compose down`. See [deployment](docs/DEPLOYMENT.md) for existing databases and role provisioning.

**Optional ranking** requires a trusted HTTPS `ANALYST_URL`, `ANALYST_MODEL`, `ANALYST_KEY` and a separate random `ANALYST_ACCESS_TOKEN` of at least 32 characters. Only a private API client should send `X-Analyst-Token`. The Compose proxy strips it. Leave these settings blank for deterministic operation. Provider tests use mocks.

## API overview

All **17 GET and three POST operations** below share the `/api` prefix. See [route definitions](backend/main.py), [request contracts](docs/TECHNICAL_GUIDE.md#v3-request-contracts) and [interactive OpenAPI documentation](http://127.0.0.1:8000/docs).

| Purpose | Method | Paths |
|---|---|---|
| Process, loaded state, usable coverage | GET | `/live`, `/health`, `/ready` |
| Markets | GET | `/overview`, `/countries`, `/countries/{code}`, `/countries/{code}/history`, `/compare` |
| Analysis | GET | `/risk/{code}`, `/forecast/{code}`, `/anomalies/{code}`, `/reports/{code}` |
| Operations and history | GET | `/freshness`, `/quality`, `/pipeline`, `/vintages`, `/revisions` |
| Scenarios and evidence | POST | `/stress`, `/diversification`, `/analyst` |

Replay a dated US brief from a freshly seeded local instance in a second terminal. Inspect the response headers for the data vintage and method version. Comparing the digest with itself provides a zero-change control.

```bash
api=http://127.0.0.1:8000/api
digest=$(curl -fsS "$api/vintages" | python3 -c 'import json,sys; print(json.load(sys.stdin)["active"])')
curl -fsi "$api/reports/USA?period=2026-10&vintage=$digest"
curl -fsS "$api/revisions?before=$digest&after=$digest"
```

## Testing and reproducibility

Use the activated development environment. For exact historical review, use commit `98d8c85` in a separate checkout and retain the bundled snapshot.

```bash
python -m pip check
ruff check backend pipelines scripts tests
ruff format --check backend pipelines scripts tests
python -m pytest -q
python -m pytest -q tests/test_semantics.py tests/test_analyst.py
python -m pytest -q tests/test_compare_origins.py
npm --prefix frontend run lint
npm --prefix frontend run build
python -m scripts.findings
scripts/reproduce.sh
```

[Reproduction](scripts/reproduce.sh) streams regenerated results into comparisons, leaving references intact. It checks the V2 [evaluation](docs/evaluation.csv) (288 rows), [diagnostics](docs/diagnostics.csv) (24), synthetic injections (270), V2 and V3 ledgers (56,448 and 209,664) and V3 statistics (13,824). Statistics are recomputed from the committed V3 ledger. Counts exclude headers. [Origin tests](tests/test_origins.py) independently reconstruct V2 scores.

For HTTP and browser integration install Chromium and its OS prerequisites. The optional PostgreSQL commands require a local PostgreSQL 17 installation with server binaries, a non-root user and OpenSSL.

```bash
(cd frontend && npx playwright install chromium --only-shell)
mkdir -p .local
DATABASE_URL="sqlite:///$PWD/.local/check-$$.db" scripts/integration.sh

export PGBIN="$(pg_config --bindir)"
scripts/local_postgres.sh test
scripts/local_postgres.sh browser
```

Run the security checks separately. Advisory lookups require network access. The heuristic scan covers tracked and nonignored new files and excludes Git history and container images.

```bash
python -m venv .local/audit
.local/audit/bin/pip install pip-audit detect-secrets
PATH="$PWD/.local/audit/bin:$PATH" scripts/scan.sh
.local/audit/bin/pip-audit --disable-pip --no-deps -r requirements-dev.txt
npm --prefix frontend audit --audit-level=high
```

## Repository structure

```text
.github/workflows/ci.yml   Hosted verification
backend/                   API, persistence, analytics, intent and claims
pipelines/                 Source adapters, migration, activation and bootstrap
data/                      Institutional snapshot and provenance
frontend/src/              React views, charts and shared workspace state
frontend/e2e/              Chromium workflows
scripts/                   Launchers, experiments, reproduction and scanning
tests/                     Python unit, contract and integration tests
docs/                      Guides, evaluation evidence and screenshots
compose.yaml               Private PostgreSQL, API and web stack
```

## Known limitations

Country aggregates omit products, counterparties and buyer credit. Forecasts are experimental, error bands undercovered and only one institutional vintage is bundled. Synthetic revisions and anomaly injections demonstrate behavior under controlled conditions. The analyst supports limited English intent. Risk weights are heuristic and currency scenarios omit hedge costs and behavioral changes.

External user validation, live provider behavior, production load and deployment-specific security remain unverified. Keep the application private. It has no general user authentication system. Hosted Compose checks establish integration behavior only.

## Documentation index

| Area | Further reading |
|---|---|
| Architecture and operation | [System design](docs/SYSTEM_DESIGN.md) · [Data engineering](docs/DATA_ENGINEERING.md) · [Technical guide](docs/TECHNICAL_GUIDE.md) |
| Evidence and evaluation | [AI architecture](docs/AI_ARCHITECTURE.md) · [ML methodology](docs/ML_METHODOLOGY.md) · [Model evaluation](docs/MODEL_EVALUATION.md) |
| Review and deployment | [Security](docs/SECURITY.md) · [Deployment](docs/DEPLOYMENT.md) · [V3 specification](V3_SPEC.md) · [V3 engineering handover](HANDOVER_V3.md) |

## Development history

- [V1](HANDOVER.md) introduced public-data ingestion, market exploration and deterministic reports.
- [V2](HANDOVER_V2.md) added predictive analytics, diagnostics, scenarios and archived ingestion.
- [V3](HANDOVER_V3.md) strengthened coverage protection, semantic verification and historical replay. The subsequent [numerical correction](scripts/compare_origins.py) made ledger verification portable across floating-point environments.

## Author and license

Shrey Ahuja · Independent educational project. Codex assisted substantially with implementation, testing and documentation. See the [development attribution](docs/INTERVIEW_PREP.md).

The repository contains no standalone software license. [Publisher terms and attribution](data/README.md) apply separately to the institutional data.
