# ExportIQ V3 engineering handover

**16 December 2026, Halifax · development/v3 · private local verification**

## Executive summary and repository state

The five implementation phases are present in the working tree. All five confirmed P0 defects have regression coverage. Local checks passed for the Python suite, offline model experiments, SQLite, PostgreSQL 17.12, Chromium, TypeScript, production build, lint, dependencies and secret scan. The production forecast remains experimental. Its historical error bands still under-cover. The principal release limitations are the read-only Git metadata mount and unavailable Docker Compose.

The starting and ending HEAD is `afadd22a94240d8a5d3bd8ac4b945821cc7bb555`. The work is **uncommitted**. Automatic approval review rejected staging with “approval request failed” after Git could not create .git/index.lock on the read-only mount. No branch pointers changed. development/v2 and backup/v2-pre-audit remain at afadd22 and main remains at 8fb5dfc. No push, merge, publication, deployment or paid provider call occurred. The three pre-existing untracked files EXPORTIQ_V3_TECHNICAL_AUDIT.txt, V3_SPEC.md and V3_spec.md remain outside the implementation checkpoints. V1 and V2 handovers, the bundled observations and both V2 aggregate CSVs remain byte-for-byte unchanged.

## Local checkpoint history

Git commits are blocked. Five ordered Git binary patches under the ignored workspace directory `.local/v3-checkpoints/` preserve the changes independently of the index. The accompanying SHA256SUMS authenticates local file equality only. Preserve these files separately before cleaning the workspace. A patch requires the preceding patches in order.

| Phase and patch | Scope and verification at the gate |
|---|---|
| 01-integrity.patch | Coverage, probes, intent, typed evidence, bounded reports, uncertainty warnings and integration launcher. 127 Pytest cases, 18 HTTP endpoints and 10 SQLite browser workflows. |
| 02-replay.patch | Schema v3, restricted reader, archive resolver, revision API and V2 origin evidence. 131 Python cases with PostgreSQL enabled, 20 HTTP endpoints and 10 workflows on each engine. |
| 03-statistics.patch | Separated experiments, task and lead metrics, synthetic injections and prospective protocol. 135 Python cases and regenerated artifacts. The first injection design lost a required year-ago comparator. Moving the missing date retained missingness and made every event eligible for both detectors. |
| 04-decisions.patch | Common dates, scenario rankings, source ages and links, shared UI context, visual gaps, signed bars and export metadata. 137 Python cases, 20 HTTP endpoints and 10 SQLite browser workflows. |
| 05-assurance.patch | Additional semantic and browser cases, claim input replay, revision display, request safeguards, CI, isolated PostgreSQL launcher and documentation. Final matrix below. |

Each patch was checked and applied to a separate workspace copy, then compared against the intended tree. To reconstruct the final candidate in a new empty directory inside this repository without touching the database, index or branch, run the following from the root. Do not apply these patches over the edited working tree.

```bash
set -euo pipefail
dest=$(mktemp -d .local/v3-replay.XXXXXX)
git archive afadd22 | tar -xf - -C "$dest"
(cd .local/v3-checkpoints && sha256sum -c SHA256SUMS)
for patch in .local/v3-checkpoints/0*.patch; do
  git apply --check -p2 --directory="$dest" "$patch"
  git apply -p2 --directory="$dest" "$patch"
done
diff -qr "$dest" .local/v3-checkpoints/after
```

## Architecture and P0 evidence

The [architecture](docs/SYSTEM_DESIGN.md) retains a single CLI writer, FastAPI reader and React interface. [Data engineering](docs/DATA_ENGINEERING.md) describes versioning and transactions. Requests read active rows under a consistent transaction or obtain the entire selected dataset from a digest-verified archive. Calculations share dated series, and controlled claims are recomputed before wording. Optional ranking has no narrative authority. Analytics do not write user scenarios.

| Defect | Change and evidence |
|---|---|
| D01 | [Coverage tests](tests/test_coverage.py) reduce the 4,004-row trade input to 26 rows. Activation fails and the complete prior mapping survives. Minimums are 96 consecutive trade months including a 96-month common national calendar, five annual observations per indicator and 61 FX quotes per market. Unexpected removals fail. A forward FX roll can drop a prefix without shrinking the sample. Corrections, additions and repeat load are exercised. Explicit archive recovery retains absolute quality checks. |
| D02 | GET /api/live checks the process. /api/health checks database access and loaded state. /api/ready shares the activation coverage predicate and returns 503 for unusable calendars. Collection and period ages can produce warnings while data remain usable. [API tests](tests/test_api.py) cover empty startup. Compose gates on readiness. |
| A01 | [Intent resolution](backend/intent.py) checks explicit geography, indicator, flow, periods and horizon. Unsupported historical questions abstain. A one-year trade request maps to 12 months and both flows can be requested together. |
| A02 | [Claim verification](backend/claims.py) binds request context, unrounded values, units, comparisons, evidence, method, assumptions and vintage. The report schema recomputes inputs and renders canonical sections to reject false prose with valid reference numbers. Invalid items can be withheld individually. |
| F01 | Forecast API, dashboard, analyst and [methodology](docs/ML_METHODOLOGY.md) distinguish the nominal 90% target from measured historical coverage, show the horizon and origin count and flag calibration reuse. Each 12-month evaluation has one full origin. There is no future coverage guarantee. |

### Semantic evaluation

[Golden corpus](tests/test_semantics.py) passed 49 cases. In the direct verifier and serialized-brief paths, 12 of 12 single-field mutations were rejected per path. For each of value, market, period, unit, direction, comparison reference, citation IDs, vintage, indicator, method, version and claim ID, both paths rejected the change. The positive fixture uses 80 to 100 CAD million, yielding 25% growth. Additional checks rejected conversion errors, false prose and altered model, origin, horizon, limitations and band context. Missing baselines withhold growth. All 21 unsupported questions abstained explicitly, with evidence returned on 0 of 21. The simulated timeout retained deterministic evidence in 1 of 1 fallback fixtures. The combined [provider suite](tests/test_analyst.py) and corpus passed 58 cases. These finite synthetic tests do not establish general language understanding, upstream data correctness or universal hallucination prevention.

## Historical replay, database changes and API

The migration creates active_vintage, initializes the pointer from successful history, and records schema version 3. V1 rows are archived first. SQLite enables FK enforcement and recursive triggers. PostgreSQL keeps direct archive access denied. A fixed-search-path function reads one digest backed by a successful run. Re-run provisioning for reader grants. Back up existing data before migration. See [security](docs/SECURITY.md) and [deployment](docs/DEPLOYMENT.md).

Replay the bundled brief using the following example with a local API. The digest is over canonical uncompressed bundles. It differs from the compressed snapshot checksum.

```bash
D=26b39b6fe02e126187cc52c12ff27337d4aadc2f2739fd13bc8e360dc6197566
curl -fsS http://127.0.0.1:8000/api/vintages
curl -fsS "http://127.0.0.1:8000/api/reports/USA?period=2026-10&vintage=$D"
curl -fsS "http://127.0.0.1:8000/api/revisions?before=$D&after=$D"
```

[Replay integration](tests/test_replay.py) changed one synthetic US export amount after archiving the original. The comparison found one revision and 8,958 unchanged observations. Concurrent historical reads reconstructed the original report without replacing current values. Metadata-only changes produced zero revisions. Tests cover additions, removals, corrupted bytes, unknown digests, writer contention, triggers, rollback and reader restrictions. The PostgreSQL tests use a new database on a private socket. SQLite replay uses a read-only connection. The provided evidence is a single collected vintage. No institutional change or historical release schedule is inferred.

There are 17 GET and three POST routes. The new GET paths are /api/live, /api/vintages and /api/revisions. [API contracts](docs/TECHNICAL_GUIDE.md#v3-request-contracts) detail optional vintage parameters, X-Data-Vintage and X-Method-Version headers, common comparisons, period selection, report claims, forecast status, risk scenarios and freshness. Invalid input returns 422, unknown history 404 and corrupt history 503. Public-demo mode additionally blocks private archive operations. Operational endpoints remain live.

## Model evidence and limitations

[V2 table](docs/evaluation.csv) and [V2 diagnostic counts](docs/diagnostics.csv) were retained. The [V2 ledger](docs/origins_v2.csv.gz) contains 56,448 validation and test rows. [Independent reconstruction](tests/test_origins.py) matches all 288 model evaluations to six decimal places. The [V3 ledger](docs/origins_v3.csv.gz) has 209,664 rows across selection, calibration and evaluation. Each row identifies its market, flow, method, vintage, model, training window, scale factors, lead, target, prediction, actual and signed error. Bounds are available on evaluation rows. The [score table](docs/statistics_v3.csv) gives per-lead and per-task results including zero-denominator handling.

| Equal-weight means across 72 tasks per block | Selected MAE, CAD M | Fixed smoothing MAE | Seasonal naive MAE | Historical coverage | Mean band width, CAD M |
|---|---:|---:|---:|---:|---:|
| V2 ending Oct 2026 | 590.93 | 502.14 | 876.74 | 67.81% | See origin bounds |
| V3 experiment ending Oct 2025 | 478.97 | 468.11 | 532.53 | 84.86% | 1,436.86 |
| V3 experiment ending Oct 2026 | 516.48 | 502.14 | 876.74 | 71.38% | 1,501.66 |

The historical V2 comparison had 60 lower errors, one tie and 11 higher errors against naive. Those counts are not accuracy. The [V3 experiment](docs/MODEL_EVALUATION.md) separates 24 selection and 24 calibration origins before each test block, scales calibration errors with training-only information and checks a simpler two-model selector. Fixed smoothing achieved lower mean MAE in both blocks. The dashboard keeps the V2 method to avoid tuning on inspected results. Paths overlap, blocks share training history and publication lags are unknown. No independent-sample inference or prospective result is claimed. [Future scoring protocol](docs/ML_METHODOLOGY.md#prospective-protocol-no-results-yet) remains unexecuted.

The [synthetic benchmark](docs/injections.csv) used 18 paths with 72 eligible events. MAD detected 44 and Isolation Forest detected 8, all already detected by MAD. The union flagged 102 injected months and 118 of 1,152 quiet months. Forest added eight quiet alerts. The union mean delay among hits was 0.045 months. Quiet burden cannot be interpreted as a measured false-positive rate. Median combined detector timings in the corrected fixture run were 585.42 ms with an empty diagnostic cache and 0.505 ms warm. Timings vary. The forest remains exploratory.

## Dashboard and decision workflow

Select an archive, choose a trade month, search for a market and follow it to comparison, sensitivity or a report. Comparison can use common annual and FX samples. Risk rankings align all tracked markets in common mode. They use the original 30/35/35 growth, inflation and volatility assumptions, custom weights and three 60/20/20 emphasis cases. Inspect dated inputs, transformations, effective shares, dominant contributions, scenario deltas, ties and rank range. Highest risk is first. Missing components redistribute weights. [Known-answer tests](tests/test_decisions.py) cover independent flow dates, scaling, ties and period alignment.

The UI distinguishes signed bars, missing periods, tracked-market HHI, national shares, detector counts and source-specific age warnings. CSV includes the active assumptions and digest. Printable briefs carry input dates and methodology. Switching vintage resets controls. Forecasts and scenarios use latest available evidence within the selected vintage. Explain transfers hypothetical assumptions to the analyst in memory. FX calculations assume fixed cash flows and a costless perfect hedge. HHI alone cannot predict losses. Rankings are illustrative and provide no credit or market-entry recommendation.

## Verification matrix and local startup

Python 3.14.4, Node 22.22.1, PostgreSQL 17.12, Linux and the existing local Chromium installation were used. The starting suite passed 90 tests. The historical V2 browser and HTTP counts come from [the V2 handover](HANDOVER_V2.md). Use [the README](README.md) for a clean virtual environment and npm installation. In this prepared workspace the local startup command is `scripts/dev.sh`. To isolate startup, use `DATABASE_URL="sqlite:///$PWD/.local/demo-$$.db" scripts/dev.sh`. Open http://127.0.0.1:5173 and http://127.0.0.1:8000/docs.

The following environment matches the local verification paths. The PostgreSQL commands each create a separate cluster under .local. The UI checks used loopback ports and were stopped on completion.

```bash
export PATH="$PWD/.venv/bin:$PATH"
export TMPDIR="$PWD/.local/tmp" PLAYWRIGHT_BROWSERS_PATH="$PWD/.local/browsers"
export NPM_CONFIG_CACHE="$PWD/.local/npm" PIP_CACHE_DIR="$PWD/.local/pip"
export PGBIN="$PWD/.local/pg/node_modules/@embedded-postgres/linux-x64/native/bin"
export DATABASE_URL="sqlite:///$PWD/.local/v3isolated.db"
```

| Command or gate | Observed result |
|---|---|
| `python -m pip check` | No broken requirements |
| `ruff check backend pipelines scripts tests` and `ruff format --check backend pipelines scripts tests` | Passed, 43 files formatted |
| `python -m pytest -q` | 155 passed |
| `python -m pytest -q tests/test_semantics.py` | 49 passed |
| `python -m pytest -q tests/test_semantics.py tests/test_analyst.py` | 58 passed |
| `scripts/local_postgres.sh test` | 156 passed, including the additional PostgreSQL migration and reader case. This runs the normal suite plus PostgreSQL coverage. |
| `npm --prefix frontend run lint` and `npm --prefix frontend run build` | ESLint, TypeScript no-emit check and production Vite build passed |
| `BENCHMARK=1 scripts/integration.sh` | SQLite, all 20 HTTP checks and 18 Chromium workflows passed |
| `BENCHMARK=1 API_PORT=8216 WEB_PORT=5216 scripts/local_postgres.sh browser` | PostgreSQL reader, all 20 HTTP checks and 18 Chromium workflows passed |
| `scripts/reproduce.sh` | V2 aggregate forecast and diagnostic CSVs, both decompressed ledgers, V3 statistics and synthetic injections regenerated without differences. Runs scripts.findings for summary results. |
| `npm --prefix frontend audit` | Zero reported vulnerabilities |
| `.local/audit/bin/pip-audit --disable-pip --no-deps -r requirements-dev.txt --cache-dir .local/cache` | No known vulnerabilities reported for supplied pins. Requirements lack full package hashes. |
| `PATH="$PWD/.local/audit/bin:$PATH" scripts/scan.sh` | Zero heuristic findings on tracked and nonignored new files |
| `git diff --check` and `git diff --exit-code afadd22 -- data/observations.json.gz docs/evaluation.csv docs/diagnostics.csv HANDOVER.md HANDOVER_V2.md` | Passed |
| Docker Compose and hosted GitHub Actions | Unverified. Docker Compose command unavailable and Docker daemon socket denied access. CI configuration extended locally. |

The launchers run scripts/smoke.py and npm --prefix frontend test. The [browser suite](frontend/e2e/v3.spec.ts) adds eight workflows to the previous ten. It checks archive selection and comparisons, refusal and evidence, keyboard navigation, rank sensitivity, mobile forecast warnings, synthetic gaps, source links, signed bar geometry and downloaded CSV cells.

[Benchmark](scripts/benchmark.py) first request / median of next ten in milliseconds, including loopback transfer. SQLite measured overview 18.84 / 14.71, forecast 19.83 / 2.77, anomalies 1174.29 / 3.48 and pipeline 22.27 / 13.13. PostgreSQL measured 23.98 / 19.77, 22.70 / 3.79, 1261.87 / 4.58 and 24.33 / 18.04 respectively. These are sequential samples, with no capacity claim. No performance optimization was introduced.

## Rollback, remaining limitations and next work

Use a separate copy from `git archive afadd22` and the pre-upgrade backup to run V2. To examine an intermediate state, apply only the desired patch prefix to a fresh baseline copy. Never mix V2 writers with the V3 active pointer. There is no automatic schema downgrade. For data recovery alone, verify a known digest and backup first, then use `python -m pipelines.ingest --restore DIGEST` with the intended writer connection. Historical analysis uses the query parameter and does not require restoration.

1. Preserve the patch set and create local commits once Git metadata is writable. Verify the private Compose stack and hosted CI separately in an authorized environment.
2. Keep accumulating genuine release vintages for prospective scoring. Verification used the [bundled institutional data](data/README.md), synthetic perturbations and provider mocks. Live refresh and live LLM ranking were not exercised for V3.
3. Investigate interval instability and review flags with domain experts. Known limitations include narrow English intent coverage, reliance on shared calculation code, heuristic freshness thresholds, archive decompression per request and no formal accessibility audit. Browser coverage is Chromium only.
4. Keep this application private. Scanners cover known advisories and likely secrets, excluding ignored files, history and container images. No authentication system, external scheduler or deployment was added. Reviewed code references and development attribution appear in [interview preparation](docs/INTERVIEW_PREP.md) and [résumé evidence](docs/RESUME.md).
