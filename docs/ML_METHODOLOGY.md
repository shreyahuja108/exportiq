# Forecasting and anomaly methodology

ExportIQ is an independent educational tool. All projections are experimental. They provide no financial advice or validated commercial predictions.

## Data contract

Each series is one Statistics Canada partner and one flow in nominal CAD millions. Observations are seasonally adjusted and use a balance of payments basis. See [source provenance](../data/README.md). No macro series, contemporaneous exchange rates or later target values enter the features. Zero trade is a valid observation.

Year and month define the calendar. The forecaster rejects short, nonfinite or interrupted series with HTTP 422. It never compresses time or imputes missing months. It assumes the first and last available observations delimit the sample. Check the last date for stale data. Diagnostics skip unavailable pairs and count interior gaps. Entirely absent boundary months cannot be inferred from a single series.

## Repeated experiments

For n monthly observations indexed from zero and horizon h in {3, 6, 12}, set s = n − 12. At origin t train on indices [0,t) and predict [t,t+h).

1. Score each candidate at 24 successive validation origins from s − h − 23 through s − h. Require at least 48 training observations at the earliest origin. Every validation target precedes s.
2. Select the lowest validation MAE for that market, flow and horizon. Exact ties favor the earlier candidate below. Freeze its identity and the interval radii.
3. Test all candidates at origins s through n − h inclusive. This yields 10, 7 or 1 complete paths. At later origins, earlier test months are already observed and can enter training. No training step receives a target at or after its origin.
4. Refit using all available observations and project from the last month. This path has no measured future outcomes yet. The model can differ across horizons.

The split uses observation dates within one revision vintage. Revisions, historical release lags and genuine publication-time availability are unknown. A rolling evaluation here cannot reconstruct decisions made before the archive existed.

## Candidate definitions

| Candidate | Estimator and rationale |
|---|---|
| Seasonal naive | Predict the same month one year earlier. A simple comparator for recurring residual patterns. |
| Exponential smoothing | Initialize L₀ = y₀. Update Lₜ = αyₜ + (1 − α)Lₜ₋₁. Choose α from 0.1, 0.2, …, 1 by minimum one-step squared error inside each training prefix. Forecast the final level at every lead. Useful for adjusted flows that change level. |
| Seasonal ARIMA | Restricted SARIMA(1,0,0)(0,1,0)₁₂ with intercept. Fit dₜ = yₜ − yₜ₋₁ = c + φdₜ₋₁ + εₜ by conditional least squares, bound φ to ±0.98 and recompute c from the sample means. Iterate d and add each year-ago level. This tests persistence of annual differences without a large parameter search. |
| Lag ridge | Regress levels on standardized lags 1, 2, 3, 6 and 12. Sample means and population standard deviations come from training rows only. Use scale 1 for constant features. β = (ZᵀZ + 10I)⁻¹Zᵀ(y − ȳ), solved as a linear system. Add ȳ back and feed predictions recursively into later lag features. Fixed shrinkage limits sensitivity to correlated inputs in small samples. |

Negative ARIMA and ridge predictions are floored at zero. The fixed lag set and penalty avoid further tuning on the test period. No model uses external drivers, policy interventions or learnt correlations between markets.

## Errors and uncertainty

For each candidate, flatten all origin and lead pairs in the relevant block. Let e = prediction − observed. MAE = mean(|e|), RMSE = √mean(e²) and MAPE = 100 mean(|e / observed|). MAPE is null if any denominator is zero or negative. Even a small positive denominator can dominate it. Overlapping paths weight some dates repeatedly and do not give independent samples.

For each lead separately, sort the 24 absolute validation errors of the selected candidate. The 90th percentile using the higher neighboring order statistic is the 22nd smallest. Given radius r and point f, report [max(0,f − r), f + r]. Test coverage is 100 times the fraction of origin and lead pairs where |e| ≤ r at that lead. There is no joint path guarantee. Model selection reuses the calibration block, the sample is small and shocks can change the error distribution. [Measured coverage](MODEL_EVALUATION.md) falls well short of the target. Do not size commitments using these intervals.

## Prior-only anomaly diagnostics

- Calculate dₜ = yₜ − yₜ₋₁₂. This reduces residual calendar effects. Over the previous 36 calendar months require at least 24 valid differences. Let m = median(d) and MAD = median(|d − m|) in that window. Flag |(dₜ − m) / (1.4826 MAD)| ≥ 3.5 by default. With zero MAD flag a departure from m and leave the standardized score undefined.
- Train a 64-tree Isolation Forest with seed 17 on pairs (dₜ, dₜ − dₜ₋₁). This can flag unusual combinations of annual movement and abrupt shifts. Using raw monthly change produced a false January flag in a synthetic repeating seasonal fixture. The differenced features fixed that case.
- Refit at every twelfth observed row beginning at the start. Use only earlier complete pairs from the previous 60 calendar months, with at least 36 pairs. Score the following block without updating its model. Flag negative scikit-learn score_samples ≥ 0.65 by default. The score ranks unusual observations and has no probability interpretation.
- Show the union and explain each applicable rule. Thresholds are analyst controls. Short trailing references adapt to structural breaks with a lag. Persistent breaks, revisions, volatility changes or a shock in the previous year's comparator can all trigger flags. Investigate primary sources before attributing causes.

Tests perturb future observations and check earlier statistics, model choices and recursive paths. There are no labelled anomalies for computing detection accuracy.
