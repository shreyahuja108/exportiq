# ExportIQ technical guide

This guide explains the original workflows that remain in V3. Continue with [system design](SYSTEM_DESIGN.md), [data upgrades](DATA_ENGINEERING.md), [models](ML_METHODOLOGY.md) and [the analyst](AI_ARCHITECTURE.md) for the new modules.

## Start with a question

Imagine an exporter invoicing a Japanese customer in yen. The analyst wants to understand recent shipments, exchange-rate fluctuations and economic growth. Search for Japan, open Country explorer and choose Exchange rate. Now switch to Risk analysis, increase the FX weight and read the contribution table. Open Intelligence reports to see the dated evidence. Changing weights affects the scenario on the risk page only. The report deliberately describes observed conditions.

## Repository map

| Location | Responsibility |
|---|---|
| `backend/catalog.py` | Authoritative market names, ISO codes, currencies, metric codes, publisher mapping |
| `pipelines/sources.py` | HTTP clients, transformation, validation, deduplication and quality counts |
| `pipelines/ingest.py` | Command-line orchestration, snapshot parsing and optional snapshot writing |
| `backend/database.py` | Configuration, logging, SQLAlchemy models, transaction and chronological reads |
| `backend/analytics.py` | Functions that calculate market profiles, risk, opportunity and the national timeline |
| `backend/reports.py` | Text templates and numbered evidence |
| `backend/main.py`, `backend/schemas.py` | FastAPI routing, request validation, response contracts and startup |
| `frontend/src/main.tsx` | Page routing, navigation, market search and global source status |
| `frontend/src/data.ts`, `common.tsx` | API types, fetching, formatting, CSV and shared controls |
| `Overview.tsx`, `Pages.tsx`, `charts.tsx`, `style.css` | Page components, chart controls, visual hierarchy and responsive layout |
| `tests/`, `frontend/e2e/`, `scripts/` | Automated tests, HTTP checks, local launcher and secret scanning |

## Follow a record from source to screen

1. Run `.venv/bin/python -m pipelines.ingest`. Python loads the package from the project root. A shared HTTPX client uses a 35-second timeout for network operations. The adapter retries transport errors, HTTP 429 and 5xx twice after one and two seconds. A permanent HTTP error fails immediately.
2. Statistics Canada publishes a ZIP. The reader checks the named CSV entry's declared size, opens that member in memory and lets Pandas parse the columns. Filters choose Canada, balance of payments, seasonally adjusted, Import or Export, dates since 2014 and the catalogue partners plus All countries. Unit checks protect against a silent change from millions to dollars. An amount remains in millions throughout the API.
3. The World Bank adapter requests four annual indicators for the catalogue. It checks that the response fits one page, the length agrees with the reported total and the indicator ID is the one requested. A null is counted and skipped. An explicitly missing recent figure does not erase a usable older observation.
4. The Bank of Canada adapter reads daily FX observations. Each series name is formed from FX, a foreign currency code and CAD. Multiple countries can share a currency. The request asks for the latest 365 observations per series. Different currencies in the provider group can have different calendars or end dates.
5. Normalization turns every retained value into a Pydantic Point. It validates the market, metric, finite number, canonical period, units' sign constraints and permitted national series. A bundle checks that periods are no later than retrieval and that all required market/metric pairs appear at least once. These checks cannot prove a publisher supplied every expected date.
6. A dictionary keyed by market, metric and period drops equal duplicates. A conflicting duplicate aborts ingestion. All bundles are validated before persistence. A failed fetch leaves the previous database intact. A database error rolls back the transaction.
7. The API queries the committed rows. In memory, a nested mapping holds country → metric → ordered period → value. The analytics functions can therefore run in tests without a web server or database.
8. A React component requests a relative URL such as `/api/countries/JPN/history`. Vite or Nginx forwards it to FastAPI. The client aborts obsolete fetches when input changes, times out after 15 seconds and exposes retry controls. Recharts renders the returned series. The table toggle uses the same data.

## Storage and configuration

A relational table can hold all frequencies because every metric has one fixed calendar and one unit. Canonical strings YYYY, YYYY-MM and YYYY-MM-DD sort chronologically within a metric. Never compare two frequencies as if they described the same observation.

| Table | Key | Purpose |
|---|---|---|
| observations | (market, metric, period) | A numeric value and the owning source. ALL is reserved for Canadian trade totals |
| batches | source | UTC ingestion timestamp plus a JSON object of counts, latest period and request URLs |

The composite primary key enforces uniqueness independently of Python. The writer replaces each owned source set inside a single transaction. Repeating a snapshot gives identical observations and timestamps. Repeating a live request records a new collection time and may incorporate revisions. A full replacement is practical for thousands of rows. V3 rejects historical loss except for qualified rolling FX windows and explicit restores. The archive, active pointer and staged rows commit together. See the data engineering guide for the new tables.

A useful reconciliation query works in SQLite and PostgreSQL.

```sql
SELECT market, metric, MIN(period) AS first_period,
       MAX(period) AS last_period, COUNT(*) AS observations
FROM observations
WHERE market IN ('ALL', 'JPN')
GROUP BY market, metric
ORDER BY market, metric;
```

The optional .env file is read at startup. DATABASE_URL overrides other settings. Compose uses POSTGRES_HOST and POSTGRES_PASSWORD, with a SQLAlchemy URL object to handle special characters. Without a database setting the engine selects SQLite. Tables are created with SQLAlchemy metadata. AUTO_SEED defaults to true, which imports the validated snapshot if no source batch exists. For a deliberate empty state set AUTO_SEED=false and use a new database.

Run one startup worker against an empty database. For a larger deployment use a dedicated migration and ingestion job, then run stateless API workers with AUTO_SEED=false. Restrict the web role to reads once schema initialization has been separated.

## Calculations

All examples below are **synthetic teaching examples**. The dashboard fetches actual observations.

### Trade

Exports X and imports M produce balance X − M and total trade X + M. Growth is 100 × (X now / X twelve months earlier − 1). A missing baseline or zero denominator makes growth unavailable. A balance can switch signs, so the overview reports the absolute monetary difference from last year, with an arrow for direction. Concentration changes are index points.

The destination chart divides the five leading tracked markets by the published national total. Other is the residual including untracked destinations. The HHI instead uses each tracked country's share of the tracked sum. A two-market example with shares of 80% and 20% yields 80² + 20² = 6,800. Missing any tracked destination or a zero sum suppresses HHI. A large HHI measures concentration within this selection only.

### Currency

For each of the latest 60 intervals, compute the natural log of the ratio of consecutive CAD quotes. Volatility is their sample standard deviation, using a denominator of 59, multiplied by √252 and 100. It requires 61 positive quotes. Annualization assumes comparable trading-day variation. A gap between quotes can introduce a multi-day return. The measure describes dispersion, with no forecast of direction.

### Risk and sensitivity

Define cap(x) as min(100, max(0, x)). Enter percentages as percentage points. The growth component is cap(50 − 10g), inflation is cap(10 × |i|) and FX is cap(4v). The growth assumption penalizes weak growth. The absolute inflation term penalizes large price changes in either direction. These thresholds and weights are analyst choices without empirical calibration.

For growth 2, inflation 2 and volatility 5, components are 30, 20 and 20. With default weights 30, 35 and 35, the result is 9 + 7 + 7 = 23. If FX is missing, divide the weighted sum of the other observations by their active weight of 65. If active weight is zero return null. Input weights are bounded from 0 to 100 and may not all be zero.

The API raises each weight by ten units separately, recomputes the normalized score and returns the change from the selected scenario. The perturbation may exceed 100 before normalization. In the example, adding ten to growth produces (40 × 30 + 35 × 20 + 35 × 20) / 110 = 23.6 rounded. Sensitivity is +0.6. No economics changed in this experiment. Only the analyst's preference did.

### Opportunity

Average cap(50 + 10g) and cap(50 + 2y) where y is year-over-year shipment growth. Both observations are required. For g = 2 and y = 5, the score is (70 + 60) / 2 = 65. A low starting export value can create extreme growth. A higher score is a prompt to check sector demand and buyer conditions. It cannot determine profitability.

## API and report boundary

FastAPI validates query constraints before calling a handler. The database session dependency opens one session per request and closes it afterwards. Pydantic output models document fields and reject malformed responses. The request middleware logs route templates without query strings. The backend offers no public ingestion or database mutation routes.

The intelligence engine receives a market profile. Each usable observation becomes one evidence entry with source, period, label, unit and numeric value. Template text refers to its one-based index. Conditional rules compare signs of growth indicators, mention currency exposure when volatility exists and list missing evidence. A response validator checks sections, citation indices, claim inputs and canonical wording. Before rendering, each claim is also checked against the request dataset. Constraining the inputs and testing the calculations remain necessary. This report route uses no LLM or learned model. The separate V2 analyst can optionally rank fixed evidence.

## Development and debugging

- Start with the [README](../README.md) commands. In the browser, inspect the Network tab for /api requests. A failed proxy usually means the API did not start or its port differs from API_PORT.
- Check /api/health and /api/quality before debugging chart code. A healthy connection can still have zero loaded rows. Verify each market's dates through /api/countries/JPN.
- Run `.venv/bin/python -m pytest tests/test_pipeline.py -q` after changing an adapter. Add a malformed payload and a small labelled synthetic fixture for a new source. Keep tests independent of live services.
- To add a market, update the catalogue, verify provider names and FX support, include the local flag in the frontend glob, regenerate the snapshot and validate counts. To add an indicator, update the catalogue, adapter, validation, response contract, UI types, units, tests and methodology together.
- If a publisher changes its schema, preserve the last good database. Inspect a sample response and its units, update the adapter and test the replacement import in a separate database before refreshing the main one.

## Acceptance checks

| Requirement | Evidence |
|---|---|
| A new user can explore real data without connecting to publishers | First-boot test and compressed snapshot |
| A second ingestion neither duplicates rows nor partially replaces a failed batch | Repeat and rollback database test |
| Missing and malformed evidence is handled explicitly | Pipeline tests, report schema tests and missing-evidence fixtures |
| Scores are explainable and reproducible | Formula tests and interactive contribution table |
| The user can complete an analysis in a browser | Five Playwright flows covering all six pages |
| Both supported databases serve the public contract | HTTP smoke script executed on both engines |
| Packaging and operation are documented | Compose file, CI workflow and handover with verification limits |

## V3 request contracts

Think of an observation as a coordinate in a table. A date selects a cell, while a vintage selects a saved copy of the table. A report about October can change after a November correction even when the observation month stays fixed. To repeat it you need both dates, the market, the method version and the software that implemented it.

1. Start with GET /api/vintages. Each item has a digest and first_run. The active field identifies the current projection. Append vintage to a report, market, history, overview, comparison, risk, forecast, anomaly, scenario, analyst, quality or freshness URL to read a specific archive. Public-demo mode excludes archives. Operational pipeline and health checks always describe the live service.
2. The dependency in backend/main.py holds a SQLite read transaction or PostgreSQL repeatable-read snapshot. It adds X-Data-Vintage and X-Method-Version to analytical responses. A selected archive supplies its own data through backend/vintages.py. Unknown digests return 404, malformed digests 422 and integrity failures 503. GET /api/revisions compares two successful digests. Pipeline monitor shows counts and the first twenty changes.
3. Profiles report dates.exports and dates.imports independently. dates.trade remains the export-month alias. The overview uses a national common month. An explicit period on reports and comparisons pins trade only. Unavailable evidence is absent or null. Historical trade does not roll back macroeconomic or FX observations.
4. GET /api/compare and /api/risk/{code} support mode=latest and mode=common. Latest uses each series independently. Common uses the latest shared growth and inflation year plus 61 shared FX dates across the selected comparison markets or all catalogue markets for rankings. Other series intersect separately. Insufficient shared risk observations return 422. Trade and FX remain different frequencies.
5. For the risk response inspect parts, warnings, scenarios and dates. Scores keep the original heuristic-v1 scale. Default, custom and three 60/20/20 emphasis cases compare rounded scores. Rank one has the highest illustrative risk. Ties share a competition rank, leaving a gap after ties. Rank change equals default rank minus scenario rank. Score change equals scenario score minus default score. Missing scores have no rank. A wide range signals dependence on assumptions.
6. The growth penalty reaches 100 at −5% and zero at +5%. Absolute inflation assigns the same penalty to deflation and inflation and treats zero as optimal. FX annualization assumes comparable trading days. Correlated indicators may double-count stresses. Missing inputs change effective weights. These choices have no fitted link to buyer defaults, losses or optimal allocations.
7. Reports carry parameters, method, vintage, claims, numbered evidence and rendered sections. The risk controls remain separate from observed report text. The overview CSV uses the default heuristic and carries its weights and digest. Browser state lives in memory. Switching archives resets controls to avoid carrying an unavailable month into another dataset. Use Explain to pass hypothetical cases to the analyst. Refreshing clears them.

## Reading a model experiment

Open scripts/origins.py. An origin is the final training month and lead one means the next month. The generator freezes a choice before evaluation, saves the scale of the training data and emits each prediction with its eventual outcome. Follow one row into scripts/statistics_v3.py and compare it to tests/test_statistics.py. The residual is prediction minus observation, so a negative number means the model undershot. Paths overlap, making the number of rows much larger than the number of independent time periods. Refer to [the methodology](ML_METHODOLOGY.md) before interpreting performance.
