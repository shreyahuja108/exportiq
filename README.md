# ExportIQ

**Canadian export intelligence for comparing international markets.** An independent educational project with no affiliation to Export Development Canada (EDC).

A Canadian exporter can see a surge in shipments without knowing whether the destination economy is expanding, currency movements are unusually large or customers are concentrated in one market. ExportIQ puts those questions in one workspace. Select a month, inspect a trading partner, compare alternatives and print a brief with dated evidence.

![ExportIQ overview with Canadian trade flows, destination shares and market indicators](docs/overview.png)

## Run locally

Use Python 3.14 with venv, Node 22.22 or compatible, npm, Bash and curl. Run commands from the repository root. No account, API key or database server is needed for local use.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci --prefix frontend
scripts/dev.sh
```

Open the [dashboard](http://127.0.0.1:5173) and [interactive API reference](http://127.0.0.1:8000/docs). Stop with Ctrl+C. If the ports are occupied, run `API_PORT=8100 WEB_PORT=5174 scripts/dev.sh` and open [port 5174](http://127.0.0.1:5174). The launcher starts both servers on loopback.

On first startup FastAPI initializes SQLite at `data/exportiq.db` from [the bundled public observations](data/README.md). Once dependencies are installed the application can run offline. It retains existing data on restart.

| Command | Effect |
|---|---|
| `.venv/bin/python -m pipelines.ingest` | Fetch all three sources and replace the current database contents transactionally |
| `.venv/bin/python -m pipelines.ingest --save` | Also regenerate the compressed snapshot for future installations |
| `.venv/bin/python -m pipelines.ingest --snapshot` | Replace current observations with the bundled vintage, preserving its original timestamps |

Reload the browser after a refresh. A live refresh can take several minutes if providers are slow. Schedule refreshes externally if needed. Run one writer at a time.

## Explore the application

- **Executive overview** shows Canadian exports, imports, balance and concentration, recent trade flows, destination shares and a sortable market table. Change the trade month or export the market rows to CSV.
- **Country explorer** provides seven selectable histories, currency quotes, market size and the opportunity indicator. Use the table icon to read exact periods and formatted values.
- **Market comparison** compares two to six destinations with dates and relative magnitudes.
- **Risk analysis** shows the weighted contribution of each component and the sensitivity to an additional ten weight units.
- **Intelligence reports** generates printable briefs with numbered evidence and explicit data limitations. A deterministic rule engine runs locally without an LLM or training step.
- **Data & methodology** shows ingestion dates, observation dates, quality counts, publisher links and assumptions.

## Architecture

```mermaid
flowchart LR
  SC[Statistics Canada ZIP] --> ETL
  WB[World Bank JSON] --> ETL
  FX[Bank of Canada JSON] --> ETL
  ETL[HTTPX + Pandas + Pydantic] -->|validated bundles| W[SQLAlchemy transaction]
  ETL -->|optional save| S[Compressed JSON snapshot]
  S -->|first boot or restore| W
  W --> DB[(SQLite or PostgreSQL)]
  DB --> A[Indicator calculations]
  A --> R[Evidence-based templates]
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

The **8,959 observations** include 12 markets, with an additional all-countries series for trade. Economic data are genuine provider observations. Handwritten examples in tests are synthetic. Observation dates can differ from the UTC date of collection. The header reports the most recent collection date.

## API

All routes below are read-only GET requests under `/api`. See [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) for request constraints and typed response schemas.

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

Unknown markets and unavailable months return 404. Invalid input returns 422. A profile without loaded data returns 503. An empty overview returns empty arrays so the interface can offer a retry.

## How to interpret the indicators

All merchandise figures are in CAD millions at the API boundary. GDP is in current USD. Growth and inflation are percentage points. Year-over-year export growth compares a month with the same month one year earlier. A historical trade selection still uses the latest macroeconomic and FX observations.

**Risk scores are illustrative analytical indicators. They are not validated financial risk ratings.** For real growth g, inflation i and annualized FX volatility v, cap each of `50 − 10g`, `10|i|` and `4v` to 0–100. Weight them 30/35/35 by default, redistributing weight across available observations. FX volatility uses the sample standard deviation of 60 daily log returns times √252, expressed as a percentage.

The opportunity score averages capped GDP and shipment growth components. HHI sums squared percentage shares within the tracked markets. Destination shares in the chart use **all** Canadian exports. See [worked calculations and missing-data rules](docs/TECHNICAL_GUIDE.md#calculations).

## Verification

The local verification run passed **52 Pytest cases**, **five Chromium tests**, all ten HTTP routes with SQLite and PostgreSQL, Ruff, ESLint and the production TypeScript/Vite build. For exact scope, audits and limitations see [HANDOVER.md](HANDOVER.md).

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

## Private deployment and security

For Compose v2, choose an unused local port pair 8000 and 8080. Supply a private password in an ignored .env file or export a fresh random value for a **new** database volume. Keep the same password for subsequent starts.

```bash
export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
docker compose up --build --wait
.venv/bin/python scripts/smoke.py http://127.0.0.1:8080
docker compose exec api python -m pipelines.ingest
docker compose down
```

The [Compose dashboard](http://127.0.0.1:8080) and API bind to loopback. PostgreSQL persists in a named volume. For an existing database set `DATABASE_URL` to a private SQLAlchemy `postgresql+psycopg` URL outside Compose. See [.env.example](.env.example). Compose and CI configurations were schema-checked locally. Container execution requires a working Docker daemon and Compose plugin.

This application has no identity or authorization layer. Keep it private. Before shared hosting, add authentication, TLS, least-privilege database roles, rate limits, managed secrets, backups and schema migrations. Keep credentials out of logs and version control. The ingestion CLI reads fixed provider endpoints, validates identifiers, finite values, dates and units, and reads a named ZIP entry without extracting files.

## Limits and next steps

Monthly values can be revised. The database keeps the current vintage only. Country aggregates omit customer credit, sector mix, contracts and hedges. There is no loss prediction, backtest or insurance pricing. Useful extensions include point-in-time vintages, product-level trade, freshness alerts, automated source reconciliation and an evaluation dataset for the scoring assumptions.

[Technical guide](docs/TECHNICAL_GUIDE.md) · [Interview preparation](docs/INTERVIEW_PREP.md) · [Verified résumé bullets](docs/RESUME.md) · [Handover](HANDOVER.md)
