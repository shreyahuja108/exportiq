# Recorded model evaluation

## Reproduction

Run these commands at the project root after installing the Python development lock.

```bash
.venv/bin/python -m scripts.evaluate > evaluation.local.csv
.venv/bin/python -m scripts.diagnostics > diagnostics.local.csv
diff docs/evaluation.csv evaluation.local.csv
diff docs/diagnostics.csv diagnostics.local.csv
.venv/bin/python -m pytest -q tests/test_forecast.py tests/test_anomalies.py
```

Both programs read the checked-in compressed snapshot, independent of the active database. Snapshot SHA-256 is `b32b25ce021bc231a2728bcc381c5dafdad4aa8436d512dabe530c9f5bb1c845`. Results below use 154 consecutive observations per flow from January 2014 through October 2026. The final test year runs from November 2025 through October 2026. The [methodology](ML_METHODOLOGY.md) specifies origins, transformations and limitations.

## What happened on the test year

The [full score table](evaluation.csv) has 288 rows. Each of 12 markets, two flows and three horizons produces four model evaluations. The validation rule selected smoothing 51 times, ridge 19 times, seasonal naive once and seasonal ARIMA once. Selected models beat the seasonal baseline on test MAE in 60 comparisons, tied once and lost 11 times.

| Strategy | Mean test MAE | Mean test RMSE | Mean test MAPE |
|---|---:|---:|---:|
| Seasonal naive | 876.74 | 988.70 | 21.08% |
| Exponential smoothing | 502.14 | 620.15 | 15.39% |
| Seasonal ARIMA | 764.50 | 903.09 | 18.69% |
| Lag ridge | 576.04 | 686.68 | 18.17% |
| Lowest validation MAE | 590.93 | 696.86 | 16.13% |

These are equal-weight means of 72 per-task metrics. MAE and RMSE are in CAD millions. Large partners dominate the dollar scale. Averaging per-task RMSE differs from taking a square root after pooling errors.

**Always using smoothing would have had lower mean error in this particular test year.** The app keeps the pre-test selection rule. Changing it after seeing these results would require a new untouched period for evaluation. For US exports at six months, seasonal naive won validation with MAE 3,446.54 versus 3,724.91 for smoothing. In the test year those errors were 9,369.31 and 4,805.57 respectively.

| Flow | Horizon | Test origins | Baseline MAE | Selected MAE | Selected RMSE | Selected MAPE | Interval coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| Exports | 3 | 10 | 1,222.18 | 527.36 | 661.52 | 18.17% | 70.56% |
| Exports | 6 | 7 | 1,222.48 | 1,042.56 | 1,179.66 | 19.17% | 61.51% |
| Exports | 12 | 1 | 1,181.03 | 815.00 | 984.70 | 19.02% | 63.89% |
| Imports | 3 | 10 | 546.73 | 271.58 | 354.40 | 11.90% | 78.89% |
| Imports | 6 | 7 | 536.75 | 425.54 | 486.01 | 13.97% | 70.24% |
| Imports | 12 | 1 | 551.26 | 463.51 | 514.88 | 14.54% | 61.81% |

The nominal 90% intervals averaged **67.81% coverage** across tasks. The lowest was 8.33% for 12-month Netherlands imports. There is only one complete 12-month test path per series. Treat bounds as experimental historical error ranges. A future study should separate model selection from interval calibration, allow scale to change and score new vintages without tuning on this year.

## Anomaly review

[Recorded counts](diagnostics.csv) use the default thresholds, with no interior calendar gaps. For exports, 38 median flags and 86 forest flags coincided 24 times, leaving 100 flagged observations among 1,416 eligible. For imports, 42 median flags and 77 forest flags coincided 19 times, also leaving 100 among 1,416. The forest had sufficient history for 1,128 points per flow. These counts describe review workload. No accuracy, causal attribution or outcomes were established.

## V3 evidence beside the V2 benchmark

Run `scripts/reproduce.sh` with the project virtual environment active. It compares all CSVs including decompressed [V2](origins_v2.csv.gz) and [V3](origins_v3.csv.gz) ledgers and runs [the summary script](../scripts/findings.py). The V2 ledger independently reproduces the historical table to its six decimal places in [the reconstruction test](../tests/test_origins.py). See [the V3 scoring table](statistics_v3.csv) for market, flow, horizon, lead, training scale metrics and failures. Each row below averages 72 task metrics, with nominal 90% historical error bands. Dollar figures are CAD millions.

| Evaluation end | Strategy | MAE | MASE | RMSSE | Coverage | Width |
|---|---|---:|---:|---:|---:|---:|
| Oct 2025 | Separated selection | 478.97 | 1.055 | 0.955 | 84.86% | 1436.86 |
| Oct 2025 | Naive or smoothing | 483.28 | 1.030 | 0.931 | 84.78% | 1241.56 |
| Oct 2025 | Fixed smoothing | 468.11 | 1.003 | 0.910 | 84.28% | 1097.76 |
| Oct 2025 | Seasonal naive | 532.53 | 1.348 | 1.202 | 87.03% | 1999.85 |
| Oct 2026 | Separated selection | 516.48 | 1.473 | 1.325 | 71.38% | 1501.66 |
| Oct 2026 | Naive or smoothing | 514.02 | 1.415 | 1.278 | 73.02% | 1479.16 |
| Oct 2026 | Fixed smoothing | 502.14 | 1.392 | 1.258 | 73.21% | 1460.68 |
| Oct 2026 | Seasonal naive | 876.74 | 1.988 | 1.771 | 68.91% | 1678.03 |

Four-way selection lost to naive on 8 then 12 tasks and chose smoothing 45 then 50 times. Removing one largest absolute error per task reduces mean MAE to 444.11 then 481.19. The simpler selector takes the smaller recorded selection MAE of naive and smoothing with naive first for ties. Fixed smoothing had the lowest mean dollar error of these strategies in both blocks. This retrospective observation cannot establish future superiority. Coverage fell substantially despite wider mean bands. The [prospective protocol](ML_METHODOLOGY.md) has no results.

[Synthetic events](injections.csv) yielded 44 of 72 hits for MAD, 8 for Isolation Forest and 44 for the union. Among hits the union averaged 0.045 months delay and flagged 102 injected months in total. The forest added zero event detections and eight additional alerts outside the windows. The union flagged 118 of 1,152 eligible quiet months. Keep the forest exploratory. The repeated synthetic histories share structure and these counts cannot estimate real-world precision.

### Reproduction contract

`scripts/reproduce.sh` reads committed references without overwriting them. Evaluation,
diagnostics, injections and V3 statistics retain byte comparison at their published
precision. Statistics are recomputed from the committed V3 ledger. Archive checksum
verification remains exact and independent of forecast comparison.

For the two full-precision gzip ledgers, `scripts/compare_origins.py` checks the
decompressed CSV schema, order, unique forecast keys and row count. Observations,
dates, selection flags and all other discrete fields must match exactly. Only
evaluation rows have bounds in these benchmarks. Empty cells elsewhere and
nonfinite numbers fail. The first mismatch stops verification.

Hosted run 49968452253 changed 4,656 of 56,448 V2 rows. The maximum absolute
prediction, residual or bound difference was 2.19e-11 CAD million or less.
Changing only the local OpenBLAS kernel also changed ridge and seasonal ARIMA
results. Dot products and linear solves can accumulate binary64 rounding errors
in different orders. The hosted kernel was not recorded.

Calculated amounts use the larger of 5e-11 CAD million (0.005 cents, allowing
for subtraction near zero) and 2e-15 times the larger magnitude (roughly nine
binary64 machine epsilons). Seasonal scales use only the relative tolerance.
Squared errors are compared in original units via square roots because squaring
amplifies absolute differences at large errors. Each ledger must also reconstruct
residuals and absolute errors exactly from its own prediction and observation,
and squared errors within 5e-16 relative to residual times residual. These checks
do not permit a different model choice even in a near tie.
