# ExportIQ V3 system design

A single FastAPI application serves React. A separate Python command owns data changes. Both import the same catalogue, ORM and validation code. This keeps 8,959 observations inexpensive to operate offline and avoids maintaining a queue or model service.

```mermaid
flowchart TB
  providers[Three public sources] --> adapters[HTTPX and Pandas adapters]
  adapters --> checks[Pydantic bundles]
  snapshot[Bundled vintage] --> checks
  checks --> writer[Exclusive writer]
  writer --> runs[(Execution history)]
  writer --> archive[(Immutable vintages)]
  writer --> active[(Observations and batches)]
  archive -->|verified CLI restore| checks
  active --> series[Ordered series]
  archive -->|verified read by digest| series
  series --> scores[Profiles and risk]
  series --> models[Forecasts and anomaly scores]
  series --> sims[Cash flow and allocation calculations]
  models --> evidence[Evidence selector]
  sims --> evidence
  scores --> evidence
  evidence -. optional private ranking .-> provider[LLM adapter]
  runs --> api[FastAPI]
  scores --> api
  models --> api
  sims --> api
  evidence --> claims[Recomputed claims and bounded text]
  claims --> api
  api --> browser[React and Recharts]
```

## Code map and interfaces

- The [technical guide](TECHNICAL_GUIDE.md) covers the original profile, risk, report and publisher adapters. The [writer guide](DATA_ENGINEERING.md) covers the V2 migration, transactions and replay.
- GET /api/forecast/{code} accepts metric exports or imports and horizon 3, 6 or 12. GET /api/anomalies/{code} accepts the same metric and numeric threshold from 1 to 10 and cutoff from 0.5 to 1. See [models](ML_METHODOLOGY.md).
- POST /api/stress accepts one to six cases. POST /api/diversification accepts allocation and shock dictionaries. POST /api/analyst accepts structured scope and an optional scenario. These compute results without saving user inputs. See [analyst architecture](AI_ARCHITECTURE.md).
- GET /api/pipeline accepts offset and limit (default 20, maximum 100). GET /api/health checks connectivity and reports whether any batch exists. GET /api/live is process-only. GET /api/ready checks all required calendars against the shared activation policy. Readiness does not certify freshness.
- The dashboard uses hash navigation and relative requests. Models.tsx provides chart and table views. Simulators.tsx requires resubmission after edits and hides stale results. Intelligence.tsx renders evidence and pipeline history. Scenario handoff stays in React memory until cleared or reloaded.
- API input errors return 422, unsupported markets on profile routes return 404 and database failures return 503. Pydantic validates response structures. The request guard adds trace IDs, timing and resource limits. [Security details](SECURITY.md) explain the private-use boundary.

## Scenario conventions

Amounts below are hypothetical. Let q be the latest CAD per foreign currency unit. CAD appreciation a is the fractional change in foreign currency units per CAD. The new quote is q′ = q / (1 + a). A positive 10% appreciation reduces the CAD quote by about 9.09%. Changing the sign produces a different magnitude because the rate is reciprocal.

Revenue R and costs C are base CAD equivalents. Exposure e and hedge fraction h apply equally to each. Convert percentage inputs to fractions. For k = e(1 − h)(q′/q − 1), revenue change = Rk, cost change = Ck and net change = (R − C)k. A perfect hedge holds the initial conversion rate at no cost. For R = 2,200, C = 1,100, e = 0.5, h = 0, a = 0.1, the changes are −100, −50 and −50 CAD respectively. Each case uses one market currency. Compare cases independently. There is no curve, premium, slippage, tax or hedge accounting.

For allocation percentages w summing to 100 (absolute tolerance 0.0000001) and hypothetical signed percentage demand shocks s, HHI = Σw², largest exposure = max(w), revenue impact in percent = Σws / 100. Missing shocks mean zero. HHI change = proposed − current. Each weighted indicator is Σwx / 100. A missing indicator for a positive weight suppresses the aggregate. The underlying illustrative risk indicator redistributes missing component weights as in V1. Latest periods may differ. There is no optimization, recommendation or covariance model.

## Capacity and measurement

The observation primary key supports single-market histories. Run start time is indexed for recent execution queries. The overview reads all series in one ordered query. A small process-local LRU stores 96 forecast experiments and 32 anomaly histories keyed by actual ordered observations, plus forecast horizon where relevant. A changed series produces a new key. Threshold changes reuse raw diagnostics. Striped locks limit duplicate concurrent forest fits. Cached values disappear on restart.

Run `.venv/bin/python scripts/benchmark.py http://127.0.0.1:8000` against a freshly started API. The following historical V2 elapsed milliseconds include transfer over loopback with one HTTPX client. The local PostgreSQL 17.12 process used a private Unix socket and the reader role. Each route was queried eleven times in order.

| Route | First request | Median of next ten |
|---|---:|---:|
| overview | 71.82 | 16.84 |
| forecast/JPN?horizon=6 | 20.82 | 3.06 |
| anomalies/JPN | 1,177.06 | 3.33 |
| pipeline | 3.96 | 1.72 |

Cold anomaly latency includes importing scikit-learn and fitting historical forests. These numbers represent a single local run without concurrency. If usage grows, profile database reads, precompute by vintage, separate expensive model work and cap concurrent jobs before adding workers.

## V3 request boundaries

The writer stages candidate rows and commits the archive reference and active projection together. A query resolves one immutable digest or uses a consistent active transaction. The read model remains a mapping of series to dated values. This lets the same calculations run inside replay without materializing a second database. The cost is full archive decompression and validation per historical request. No additional cache was introduced. [The handover](../HANDOVER_V3.md) records the repeated loopback measurements.

React state in workspace.ts shares assumptions across navigation. The explicit vintage is appended to analytical requests only. Dependent requests returning an unexpected digest display a reload warning. The monitor reads current run status and can show changes from the chosen archive. Scenario inputs remain in memory. A lower allocation HHI can coexist with more severe shocks, and country trade totals say little about an individual buyer's ability to pay.
