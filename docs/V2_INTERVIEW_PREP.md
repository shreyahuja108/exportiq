# ExportIQ V2 interview preparation

## Walkthrough

Begin with a Canadian exporter that has a concentrated order book and customers invoiced in foreign currencies. Show a destination in Country explorer. Then open Trade forecasting, compare the validation winner with the seasonal benchmark on the later year and explain a case where the winner lost. Investigate an unusual month without assigning a cause. Test the same CAD movement at two hedge ratios, then move part of an illustrative portfolio to another market. Use Explain to inspect the evidence. Finish with the pipeline monitor, a prior vintage and an example of failed input validation.

These exercises illustrate questions relevant to export finance and insurance. Country-level trade does not establish the credit quality of a particular buyer or the cost of a policy. This independent project has no EDC affiliation.

## Business and analytical reasoning

1. **What business decision does the dashboard support?** It helps prioritize markets for further research by showing demand indicators, currency exposure and concentration together. Actual underwriting needs buyer and contract evidence.
2. **Why track imports as well as exports?** A company paying suppliers abroad may have costs in the same currency as sales. Opposing flows can reduce net exposure.
3. **What does a quote of CAD per foreign unit mean?** Multiply foreign units by the quote to obtain CAD. A falling quote reduces CAD proceeds on an unchanged foreign invoice.
4. **Why is appreciation nonlinear in the simulator?** The user shocks foreign units per CAD. The stored quote is the reciprocal, so divide by one plus the fractional change.
5. **What does a 100% hedge assume?** The entire exposed portion converts at its starting rate without fees, quantity mismatches or timing differences. Real hedges can behave differently.
6. **Why calculate HHI?** Squaring shares gives large destinations more influence. Two equal destinations yield 5,000 and a single one yields 10,000.
7. **Can lower HHI increase losses?** Yes. Additional markets might face the same shock, have high costs or weaker buyer credit. HHI ignores those relationships.
8. **What happens if a 40% destination falls 25%?** With other markets flat, the hypothetical portfolio loses 10% of revenue. This arithmetic assumes no replacement sales.
9. **How does portfolio risk differ from default risk?** It averages illustrative macro scores. There is no observed default target, exposure at default or loss given default.
10. **Which measures would an insurer still need?** Payment history, policy terms, collateral, buyer financials and recoveries would be material. Aggregate economic data cannot supply them.

## Forecasting and validation

11. **Why retain a seasonal naive comparator for adjusted flows?** It provides a transparent reference and can capture residual annual recurrence. The evaluation also tests a level-only method.
12. **What constitutes a forecast origin?** It is the boundary after the final observation the forecaster can see. The next h observations are held out from that fit.
13. **Why avoid a random split?** A future regime could inform parameters used to predict earlier months. An expanding window respects ordering.
14. **How do you prevent overlap between validation and test targets?** End the last validation path immediately before the test year. Advance its origin backward by the whole horizon.
15. **Why allow observations from the test year in later fits?** At the later simulated origin those earlier values are known. The model choice and error radii remain fixed.
16. **How are overlapping paths counted?** Every origin and lead contributes an error. Some months contribute repeatedly, which makes errors dependent.
17. **How many 12-month paths are in the test year?** Only one complete path per series. The result is sensitive to events in that year.
18. **How is smoothing fitted?** For each training prefix evaluate ten level weights against one-step squared errors and retain the best final level.
19. **Which SARIMA was implemented?** A seasonal difference of order one followed by AR(1) with intercept and no moving-average terms. The coefficient is constrained for stability.
20. **Why ridge regression?** Recent and annual lags can correlate. A fixed squared-coefficient penalty reduces instability with few training rows.
21. **How are features standardized?** Calculate each lag's mean and population deviation on the training design only. Use a scale of one for constant columns.
22. **How do recursive predictions work?** Substitute previously predicted levels for unavailable future lags. Errors can propagate across leads.
23. **How do MAE and RMSE differ?** MAE averages absolute misses in CAD millions. Squaring before averaging makes RMSE more sensitive to large errors.
24. **When is MAPE unavailable?** A zero or negative actual suppresses it for the scored block. Small denominators can still skew valid values.
25. **What did the model competition show?** The selected candidate beat seasonal naive on 60 of 72 test MAEs. Fixed smoothing had lower mean test MAE than the selection strategy. Further testing requires fresh data.
26. **How are intervals constructed?** For each lead take the higher empirical 90th percentile of 24 absolute validation errors. Add and subtract that radius and floor the lower bound at zero.
27. **Why is a 90% target insufficient evidence of reliability?** Average observed coverage was 67.81%. Regime change, overlapping targets and reuse of validation errors limit calibration.
28. **What did the leakage tests change?** They altered later values while comparing earlier forecasts, validation metrics, model choices and anomaly results.
29. **How can revised data distort an honest split?** An old timestamp may carry a later correction unavailable at the historical origin. Replaying releases would address this.
30. **How are missing months treated?** Forecasts refuse an interrupted calendar. Diagnostics look up exact year-ago dates and skip unusable pairs.

## Anomalies and applied AI

31. **Why use median absolute deviation?** A few extreme differences have less influence on the median and MAD than on mean and standard deviation.
32. **What happens with zero MAD?** A departure from the previous median receives a special explanation. The code avoids division by zero.
33. **What does Isolation Forest add?** It can isolate rare combinations of annual change and the shift in that change. The two rules need not agree.
34. **Why did a January fixture matter?** A repeated annual reset looked unusual when the feature was raw monthly movement. Using a shift in annual differences removed that artifact.
35. **Why train in historical blocks?** The forest sees only earlier pairs. Reusing one fit for a block reduces cost at the expense of slower adaptation.
36. **How would you evaluate detection accuracy?** Collect independently reviewed events, define matching windows and evaluate precision, recall and alert burden chronologically. Present counts alone cannot estimate accuracy.
37. **What makes an answer grounded?** The server assembles each fact from typed values, dates, units and a source. Only known IDs can be returned by the ranking adapter.
38. **Where does natural language processing occur?** Local patterns map a question to supported topics. A configured provider can prioritize retrieved evidence for private requests.
39. **How do you mitigate prompt injection?** The external model receives only fixed topic labels and facts. It has no tools, free-text output channel or direct access to user questions.
40. **What if a provider invents evidence?** Validate the exact ID permutation and reject any extra fields. Use local ordering and disclose the fallback.
41. **How were provider failures tested?** Mock HTTP responses covered success, unknown references, duplicate IDs, malformed JSON, additional claims and timeouts. No live credentials were used.
42. **How are private scenarios protected?** The app computes them in memory and bypasses provider ranking. Users should still avoid confidential information.

## Python, SQL and system design

43. **Why separate pure calculations from web handlers?** The same functions power experiments, API responses and evidence construction. Tests can verify formulas without starting servers.
44. **What does Pydantic enforce?** It checks structure, finite numbers, valid periods, identities, weights and cross-field constraints at defined boundaries.
45. **Why use a composite observation key?** One market, metric and period identify a single active observation. The key prevents duplicate inserts and supports market history lookups.
46. **How would you audit coverage with SQL?** Group by market and metric and compare count, minimum period and maximum period with the expected calendar. Full gap checks need the actual period set.
47. **What makes snapshot replay idempotent?** Normalized order and timestamps yield the same digest. Replacing rows and reusing the archive leaves the same active evidence while preserving another execution record.
48. **Why record pipeline failures separately?** Rolling back the data transaction would discard the failure event. A second transaction keeps the diagnostic when the database is reachable.
49. **What prevents overlapping refreshes?** An OS file lock serializes file-backed SQLite jobs. PostgreSQL uses a dedicated connection holding a transaction advisory lock.
50. **Why distinguish health and readiness?** A reachable database can be empty. Readiness requires source records and national exports. Freshness still requires a separate check.
51. **What is the cost of caching forecasts?** A process spends memory on historical tuples and results. Bounded caches evict old entries and revised values naturally change the key.
52. **What is the first scaling bottleneck?** On the measured PostgreSQL run the first anomaly request took about 1.18 seconds versus a 3.33 ms median for the following ten. Measure realistic concurrency before choosing precomputation.
53. **How is the API isolated from writes?** The Compose bootstrap service owns schema and seed work. The API reader can select active evidence and execution metadata. No ingestion HTTP route exists.
54. **Why is private deployment still required?** There is no user authentication or distributed rate limiter. Local controls cannot establish safe multi-tenant operation.
55. **What did AI coding assistance contribute?** Codex inspected the repository, implemented code, ran experiments, debugged tests and drafted documentation. The recorded results come from executed commands. Describe personal contributions and independent review honestly, and avoid claiming unassisted authorship.
