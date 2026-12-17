# ExportIQ V3

**Canadian export intelligence for comparing international markets.** An independent educational project with no affiliation to Export Development Canada (EDC).

A Canadian exporter can see a surge in shipments without knowing whether the destination economy is expanding, currency movements are unusually large or customers are concentrated in one market. ExportIQ puts those questions in one workspace. Select a month, inspect a trading partner, compare alternatives and print a brief with dated evidence.

![ExportIQ overview with Canadian trade flows, destination shares and market indicators](docs/overview.png)

## Investigate a market

Choose a data vintage, select a trade month and follow a market through comparison, risk sensitivity and a printable brief. Historical reads verify the archive and leave active observations in place. Pipeline monitor compares the selected archive with the active dataset. Collection history begins at local ingestion. Publisher release history cannot be inferred.

See [the V3 handover](HANDOVER_V3.md) for the verification matrix and [the experiment report](docs/MODEL_EVALUATION.md) for separate chronological selection, calibration and evaluation. The production forecast retains the V2 method.

## Dashboard

Explore 12 dashboard pages and 20 read-only or calculation endpoints. Choose an export or import history, check the selected forecast against three alternatives, inspect unusual months, test a hedge or reallocation and ask for dated evidence. The monitor records refreshes and immutable data vintages.

In the V2 retrospective benchmark the validation-selected model beat seasonal naive on held-out MAE in 60 of 72 comparisons. **Historical error bands targeted 90% and averaged only 67.81% test coverage. The 12-month horizon had one test origin per series.** Forecasts are experimental and provide no financial advice or validated commercial predictions. See [all results](docs/MODEL_EVALUATION.md) and [V2 handover](HANDOVER_V2.md).

## Run locally

On a Unix workstation use Python 3.14 with venv, Node 22.22 or compatible, npm, Bash and curl. Run commands from the repository root. No account, API key or database server is needed for local use.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci --prefix frontend
scripts/dev.sh
```

Open the [dashboard](http://127.0.0.1:5173) and [interactive API reference](http://127.0.0.1:8000/docs). Stop with Ctrl+C. If the ports are occupied, run `API_PORT=8100 WEB_PORT=5174 scripts/dev.sh` and open [port 5174](http://127.0.0.1:5174). The launcher starts both servers on loopback.

For a V1 installation, [back up the database before migration](docs/DATA_ENGINEERING.md). On first startup FastAPI initializes SQLite at `data/exportiq.db` from [the bundled public observations](data/README.md). Once dependencies are installed the application can run offline. It retains existing data on restart.

| Command | Effect |
|---|---|
| `.venv/bin/python -m pipelines.ingest` | Fetch all three sources and replace the current database contents transactionally |
| `.venv/bin/python -m pipelines.ingest --save` | Also regenerate the compressed snapshot for future installations |
| `.venv/bin/python -m pipelines.ingest --snapshot` | Replace current observations with the bundled vintage, preserving its original timestamps |

Reload the browser after a refresh. A live refresh can take several minutes if providers are slow. Schedule refreshes externally if needed. The CLI rejects overlapping refreshes. See [scheduling and archived restores](docs/DATA_ENGINEERING.md).

## Explore the application

- **Executive overview** shows Canadian exports, imports, balance and concentration, recent trade flows, destination shares and a sortable market table. Change the trade month or export the market rows to CSV.
- **Country explorer** provides seven selectable histories, currency quotes, market size and the opportunity indicator. Use the table icon to read exact periods and formatted values.
- **Market comparison** compares two to six destinations with dates and relative magnitudes.
- **Risk analysis** shows the weighted contribution of each component and the sensitivity to an additional ten weight units.
- **Intelligence reports** generates printable briefs with numbered evidence and explicit data limitations. A deterministic rule engine runs locally without an LLM or training step.
- **Data & methodology** shows ingestion dates, observation dates, quality counts, publisher links and assumptions.
- **Trade forecasting** includes model evaluation, 3, 6 and 12 month paths, historical error bands and observed coverage.
- **Anomaly detection** overlays earlier-data-only MAD and Isolation Forest flags with per-observation explanations.
- **Currency stress** compares two hypothetical CAD cash flow scenarios with currency and hedge controls.
- **Diversification** compares weighted indicators, concentration and demand shocks across illustrative allocations.
- **Market analyst** retrieves facts with evidence IDs and source dates. Optional private LLM ranking is disabled by default.
- **Pipeline monitor** shows run history, per-source quality counts, retry information and collection-age warnings.

## Architecture

```mermaid
flowchart LR
  SC[Statistics Canada ZIP] --> ETL
  WB[World Bank JSON] --> ETL
  FX[Bank of Canada JSON] --> ETL
  ETL[HTTPX + Pandas + Pydantic] -->|validated bundles| W[SQLAlchemy transaction]
  ETL -->|optional save| S[Compressed JSON snapshot]
  S -->|first boot or restore| W
  W --> V[(Immutable archives)]
  V -->|SHA-256 verified historical request| A
  W --> H[(Run history)]
  H --> API
  W --> DB[(SQLite or PostgreSQL)]
  DB --> A[Indicator calculations]
  DB --> ML[Forecast evaluation and anomaly diagnostics]
  ML --> API
  DB --> SCN[Scenario calculators]
  SCN --> API
  SCN --> E[Analyst evidence]
  ML --> E
  A --> E
  E --> API
  A --> R[Verified claims and deterministic templates]
  R --> API[FastAPI + OpenAPI]
  A --> API
  DB --> API
  API --> UI[React + TypeScript + Recharts]
```

The frontend uses Vite, Tailwind CSS and local Inter fonts. Vite proxies API calls in development. Compose runs an unprivileged Nginx frontend, a Uvicorn API and PostgreSQL. JSON application logs record imports, retry attempts, request routes, status and latency. See the [technical guide](docs/TECHNICAL_GUIDE.md) for code structure and data flow.

## Sources and scope

| Provider | Used in the app | Bundled coverage |
|---|---|---|
| [Statistics Canada 12-10-0011-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1210001101) | Canadian merchandise exports and imports, seasonally adjusted on a balance of payments basis | Jan 2014 to Oct 2026 |
| [Bank of Canada Valet](https://www.bankofcanada.ca/valet/docs) | Daily CAD per unit of foreign currency | Jun 25, 2025 to Dec 11, 2026 |
| [World Bank Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures) | Real GDP growth, consumer price inflation, nominal GDP and population | 2014–2025, coverage varies |

The [UN Comtrade public preview](https://comtrade.un.org/en/api-docs) was reviewed for future product-level analysis. The current Canadian bilateral series comes from Statistics Canada. No Comtrade observations are mixed into the totals.

The **8,959 observations** include 12 markets, with an additional all-countries series for trade. Economic data are genuine provider observations. Handwritten examples in tests are synthetic. Observation dates can differ from the UTC date of collection. The header shows the oldest collection or a source review warning. Data & methodology gives source ages and series codes.

## API

The first seventeen routes below are read-only GET requests under `/api`. See [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) for request constraints and typed response schemas.

| Path | Purpose |
|---|---|
| `/health` | Database connectivity and loaded flag |
| `/countries?offset=0&limit=12` | ISO alpha-3 market catalogue and currencies |
| `/countries/JPN` | Latest metrics and observation periods |
| `/countries/JPN/history?metric=fx&limit=61` | Ascending series, up to 1,000 points per metric |
| `/overview?period=2026-10` | Monthly totals, HHI and market profiles. Omit period for the latest month |
| `/compare?codes=USA,GBR,JPN` | Ordered profiles for distinct markets |
| `/risk/JPN?growth=30&inflation=35&volatility=35` | Weighted components, baseline and sensitivity |
| `/reports/JPN` | Brief, limitations and evidence array |
| `/freshness` | Source links, latest observations and ingestion times |
| `/quality` | Counts, source request URLs and metric coverage |

| Additional GET routes | Purpose |
|---|---|
| `/live` | Process liveness without a database dependency |
| `/ready` | Active series coverage and stale source list, HTTP 503 on unusable data |
| `/vintages` | Active digest and first local run for each successful archive |
| `/revisions?before=SHA256&after=SHA256` | Economic changes by observation key and separate metadata differences |
| `/forecast/JPN?metric=exports&horizon=6` | Experimental paths, comparison and test coverage |
| `/anomalies/JPN?threshold=3.5&cutoff=0.65` | Prior-only scores and flag reasons |
| `/pipeline?offset=0&limit=20` | Recent run details and collection-age checks |

Three JSON POSTs compute results without persisting user data. Use `/stress` and `/diversification` for [scenarios](docs/SYSTEM_DESIGN.md), and `/analyst` for [evidence](docs/AI_ARCHITECTURE.md).

Pass `vintage=<64 lowercase hex digits>` to an analytical GET or POST, freshness or quality request. Omitting it reads active data. The response headers identify the digest and method family. Reports and comparisons accept `period=YYYY-MM` for trade. Risk and comparison accept `mode=common` or `mode=latest`. See [technical contracts](docs/TECHNICAL_GUIDE.md#v3-request-contracts). Unknown markets, missing archives and unavailable overview months return 404. Invalid input returns 422. A profile without loaded data returns 503. An empty overview returns empty arrays so the interface can offer a retry.

## How to interpret the indicators

All merchandise figures are in CAD millions at the API boundary. GDP is in current USD. Growth and inflation are percentage points. Year-over-year export growth compares a month with the same month one year earlier. A historical trade selection still uses the latest macroeconomic and FX observations.

**Risk scores are illustrative analytical indicators. They are not validated financial risk ratings.** For real growth g, inflation i and annualized FX volatility v, cap each of `50 − 10g`, `10|i|` and `4v` to 0–100. Weight them 30/35/35 by default, redistributing weight across available observations. FX volatility uses the sample standard deviation of 60 daily log returns times √252, expressed as a percentage.

The opportunity score averages capped GDP and shipment growth components. HHI sums squared percentage shares within the tracked markets. Destination shares in the chart use **all** Canadian exports. See [worked calculations and missing-data rules](docs/TECHNICAL_GUIDE.md#calculations).

## Verification

[V3 verification](HANDOVER_V3.md) includes archive reconstruction, semantic mutations, both database engines, browser checks, and artifact regeneration. Historical V2 verification passed 90 Pytest cases, ten Chromium tests on each database, all 17 HTTP endpoints on SQLite and PostgreSQL, Ruff, ESLint and the production TypeScript/Vite build. See [actual runs and limitations](HANDOVER_V2.md).

```bash
.venv/bin/python -m pytest -q
.venv/bin/ruff check backend pipelines scripts tests
.venv/bin/ruff format --check backend pipelines scripts tests
npm --prefix frontend run lint
npm --prefix frontend run build
# With the API running
.venv/bin/python scripts/smoke.py
(cd frontend && npx playwright install chromium --only-shell && npm test)
```

To compare both historical ledgers, statistical summaries and anomaly artifacts, activate the virtual environment and run `scripts/reproduce.sh`. For a fresh SQLite test set DATABASE_URL to an unused workspace SQLite file and run `scripts/integration.sh`. For private PostgreSQL verification see [the local scripts](docs/DEPLOYMENT.md#isolated-v3-verification).

## Private deployment and security

For private PostgreSQL operation see the [deployment guide](docs/DEPLOYMENT.md). Compose now requires a separate reader password and a one-shot schema bootstrap. Both published ports bind to loopback. Docker execution remains unverified here. Keep the application private. It lacks user authentication. Review [security controls and limits](docs/SECURITY.md).

## Limits and next steps

Country aggregates omit sector mix and buyer credit. Data can be revised. Historical evaluation uses a single revised vintage. Confidence in intervals requires further calibration and genuinely new observations. Future work includes prospective scoring across archived releases, labelled anomaly review and product-level trade. No loss prediction or insurance pricing is provided.

[Technical guide](docs/TECHNICAL_GUIDE.md) · [System design](docs/SYSTEM_DESIGN.md) · [ML methodology](docs/ML_METHODOLOGY.md) · [Interview preparation](docs/INTERVIEW_PREP.md) · [Verified résumé bullets](docs/RESUME.md) · [Handover](HANDOVER_V3.md)
