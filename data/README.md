# Offline evidence

`observations.json.gz` is a compressed JSON list of three validated source bundles from a live run. Each stores the provider name, exact request URLs, UTC ingestion time, duplicate and missing counts and rows of market, metric, period and value. No fabricated rows or forward fills are included.

| Source | Retrieved in UTC | Rows | Explicit gaps | Duplicates |
|---|---|---:|---:|---:|
| Statistics Canada | 2026-12-14 03:43:46 | 4,004 | 0 | 0 |
| Bank of Canada | 2026-12-14 03:43:46 | 4,380 | 0 | 0 |
| World Bank | 2026-12-14 03:45:01 | 575 | 1 | 0 |

Derived from [Statistics Canada table 12-10-0011-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1210001101) under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence). The app selects monthly, seasonally adjusted exports and imports on a balance of payments basis. ALL retains the published national totals. Country names are mapped to ISO codes.

Daily rates come from the [Bank of Canada](https://www.bankofcanada.ca/rates/exchange/daily-exchange-rates/) through the FX_RATES_DAILY group. See the [Bank’s terms](https://www.bankofcanada.ca/terms/). The euro series is mapped to Germany, France and the Netherlands. Counts represent country observations, including these shared rates.

World Development Indicators come from the World Bank. See the [data terms](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets) and metadata for [GDP growth](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG), [inflation](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG), [current GDP](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD) and [population](https://data.worldbank.org/indicator/SP.POP.TOTL). US inflation is missing for 2025 in this vintage. The latest available observation is dated 2024.

To regenerate, run `.venv/bin/python -m pipelines.ingest --save` from the repository root and review the resulting coverage. Update these notes and the dashboard screenshot when changing the bundled vintage. Publisher revisions can change historical values. No provider has endorsed the derived indicators.
