# ExportIQ interview preparation

## A short walkthrough

A Canadian exporter evaluating new countries needs to connect shipment momentum to destination demand and currency variability. ExportIQ brings three public datasets into one database. It lets an analyst compare markets, inspect the evidence behind a weighted risk indicator and generate a dated brief. The project demonstrates how to make analytical choices inspectable while preserving the limits of observational data.

For a five-minute demo, begin with national exports and select an earlier trade month. Explain why the national shares and tracked-market HHI have different denominators. Search for Japan, switch the history to CAD per yen and expose the chart table. Compare Japan with two other markets. Raise the FX weight, show exactly which contribution changed and reset the scenario. End with a report citation, then confirm the provider and retrieval date on the methodology page.

An export-finance analyst could use the tool to identify questions for further investigation. A concentrated shipment portfolio may warrant examining customer diversification. Volatile exchange rates may warrant checking invoice currency and payment timing. An insurer would still need obligor financials, credit history, policy terms, country-specific legal analysis and claims evidence.

## Questions and answers

### Python and ETL

1. **Why separate source adapters from analytics?** A publisher can rename a CSV column without changing the definition of volatility. Adapters isolate those changes and the calculation tests remain independent of the network.
2. **Where does Pandas help?** Statistics Canada supplies a rectangular file with multiple accounting bases and adjustment choices. Boolean masks filter those dimensions before conversion to validated objects. Smaller JSON payloads need only normal Python collections.
3. **Why use a generator when normalizing CSV rows?** It avoids another full intermediate list of tuples. The DataFrame and deduplication dictionary still occupy memory, so the overall pipeline is not streaming.
4. **What does Pydantic validate?** It checks required fields, finite values and domain rules such as valid market/metric pairs, canonical dates, positive exchange rates and complete series coverage. It cannot detect an incorrect value that still looks plausible.
5. **How are duplicates handled?** A tuple of market, metric and period identifies an observation. Matching values increment a quality counter. Conflicting values fail the batch to avoid choosing an arbitrary winner.
6. **How is a timeout different from a bad response?** A timeout indicates a transport problem that might resolve on retry. A valid HTTP response with the wrong indicator ID suggests a contract or query issue and should fail validation.
7. **What does idempotence mean here?** Replaying the same snapshot leaves an equivalent observation set and batch metadata. A fresh network pull can legitimately change timestamps or incorporate source revisions.
8. **Why avoid filling missing numbers with zero?** Zero inflation or zero growth is a specific economic condition. A missing value says nothing about that condition. The app preserves the distinction and exposes the observed year.
9. **What would improve data quality monitoring?** Build expected calendars per source, count gaps by market, compare changes with prior vintages and require review for unusual revisions. Current counters only cover records processed by the adapters.
10. **How could a large file change the architecture?** Stream a bounded download to temporary storage, parse chunks, bulk-load a staging table, validate totals in SQL and promote the batch transactionally.

### Databases and APIs

11. **Why use a composite primary key?** It represents the actual uniqueness rule, prevents accidental double insertion and supports country and metric lookups using the index prefix.
12. **Why is source absent from that key?** Each metric currently has one authoritative source. A future reconciliation feature with two providers for the same series would need source in the key and an explicit canonical-value policy.
13. **How does rollback protect the dashboard?** The source deletes and inserts share a transaction. If a later insertion fails, the transaction rolls back the earlier deletions and inserts. A test intentionally causes this failure.
14. **Why store periods as strings?** Fixed-width ISO periods sort correctly within a frequency and preserve annual and monthly precision. A warehouse with calendar joins would benefit from explicit frequency and date dimensions.
15. **How would you retrieve the latest two observations per series in SQL?** Use ROW_NUMBER over partitions by market and metric, ordered by period descending. Filter to row numbers one and two in an outer query.
16. **What does SQLAlchemy provide?** It maps Python classes to tables, manages sessions and transactions, and generates parameterized SQL for SQLite and PostgreSQL. Database-specific behaviour still needs integration testing.
17. **When is SQLite useful?** A local portfolio demo needs one file and minimal setup. PostgreSQL is a better target for concurrent services, operational backups and independent access roles.
18. **Why use synchronous FastAPI routes?** The SQLAlchemy sessions are synchronous and the datasets are small. FastAPI can run synchronous handlers in its worker thread pool. Ingestion is a separate CLI and never blocks an HTTP request while contacting providers.
19. **How are API errors communicated?** Invalid weights and malformed lists get 422. Unknown markets get 404. Missing profile data gets 503. The client offers retry on fetch failure and a distinct empty state.
20. **Why is ingestion separate from the read API?** It keeps expensive upstream calls out of interactive requests and limits the HTTP attack surface. An operator can refresh privately without giving dashboard visitors write access.
21. **What happens if the API grows to hundreds of markets?** Move latest-value selection and aggregates into SQL, cache responses by immutable batch ID and paginate market rankings. Measure query plans and response latency before adding indexes.

### Analytics and business reasoning

22. **What is the difference between nominal GDP and GDP growth?** The app shows the economy's current USD size separately from its annual change in real output. Exchange-rate movements can affect the first even when real production is steady.
23. **Why compare exports with the same month a year earlier?** It provides a common annual horizon. Monthly values can still be driven by a single large shipment, commodity prices or revisions.
24. **Why measure HHI within tracked markets?** The database contains selected partners and a national total. A true national HHI requires every destination's individual share. Treating the entire residual as one country would inflate concentration.
25. **Why use log returns?** They express proportional moves and add across consecutive intervals. The logarithm requires positive rates, so validation rejects zero or negative quotes.
26. **Why annualize with √252?** If equally spaced daily returns have similar variance and little serial correlation, variance scales roughly with the number of trading days. Different calendars or clustered volatility weaken that assumption.
27. **Can two countries have identical FX volatility?** Yes. France, Germany and the Netherlands use the euro. Their exchange-rate evidence is shared, and treating it as independent would overstate diversification.
28. **Why cap components?** A common 0–100 range makes contributions comparable and bounds outlier influence. Capping also discards information about extremes. The raw observations remain visible.
29. **What is the most consequential scoring assumption?** The transformations and default weights encode judgments about importance. No observed default outcomes were used to fit them. The sensitivity view lets an analyst see how much the assumptions matter.
30. **Can a score fall when a weight rises?** Yes. Increasing the relative weight on a component below the current weighted mean pulls the mean down. The sensitivity calculation normalizes again after every perturbation.
31. **What is the risk of redistributing missing weights?** Countries with the same displayed score might have different evidence coverage. Inspect component observations and effective weights before comparing them.
32. **Can this system set an insurance premium?** No. Pricing needs an exposure definition, loss frequency, recovery severity, coverage terms, expenses and appropriate validation. The app has macro and trade data only.
33. **Why can an opportunity score mislead?** Fast growth from a tiny export base can score highly. Examine absolute volume, buyer demand and sector context before acting on the indicator.

### Applied AI, software delivery and design

34. **What intelligence technique is implemented?** A deterministic rule engine selects text from observable conditions, adds numbered evidence and reports gaps. It uses no model weights, training data or paid inference.
35. **How does the report constrain unsupported claims?** The templates insert only supplied observations and explicitly computed metrics. A response validator checks section completeness and matching reference numbers. Human review is still needed for interpretation.
36. **How would you add an optional language model?** Keep the template path as a fallback. Supply a bounded evidence object, request structured claims with evidence IDs, verify numeric consistency and reject unsupported output. Evaluate factuality and cost before enabling it.
37. **How would you evaluate a predictive extension?** Define an observable target and horizon. Store data as it was known at each prediction date, split by time and compare against simple baselines. Check calibration, stability and subgroup performance on held-out outcomes.
38. **How does React prevent stale results?** A fetch effect aborts obsolete requests and associates each state value with its URL. Rapid changes to risk sliders are debounced before refetching.
39. **What do browser tests add?** They exercise the proxy, HTTP contract, rendering, chart controls, download events and mobile navigation together. Unit tests alone would miss broken selectors, overflow and wiring mistakes.
40. **How would you operate the application privately?** Use a private network, authenticated reverse proxy, managed database roles, backups, migrations and alerting on stale batches. Validate the container images and CI run before relying on them.
41. **What was an actual integration failure?** A World Bank population request timed out. A retry returned the missing response and the full batch committed. The public-source adapters and deterministic snapshot keep testing independent of transient failures.

## Honest development account

This was an AI-assisted implementation. Codex read the supplied specification, generated substantial application code and documentation, queried public sources, executed local checks and corrected defects. The human project owner supplied the requirements and remains responsible for review and understanding. Describe that division accurately. Claim personal implementation or manual verification only for work you actually performed.

Before an interview, trace a request through the code, calculate a synthetic score by hand, reproduce a failing validation case and make a small change yourself. Explain the consequences of that change across the schema, UI and tests.

## V3 walkthrough and follow-up questions

Demonstrate an investigation in Japan. Select an archive and an older trade month, inspect two flows, choose common periods in Market comparison, then raise the FX weight in Risk analysis. Open a brief and point out the reference month and vintage. Explain why the brief still contains observed evidence. Compare the archived and active releases on Pipeline monitor. A single collected vintage can only show an unchanged self-comparison. Use the [synthetic replay test](../tests/test_replay.py) to show an actual numerical difference.

42. **What bug survived schema validation?** One observation for each required trade series could pass the bundle contract. The 26-row regression in tests/test_coverage.py now exercises rollback and compares every previously active value. backend/coverage.py checks usable histories as well as keys.

43. **Why do the three health probes differ?** A responding process can have a failed database connection. A reachable database can have disjoint calendars. backend/main.py exposes these conditions separately and reports stale sources even when analysis remains possible.

44. **How can a reader use old data safely?** The dependency resolves one digest into a request-local mapping. PostgreSQL grants execution of a fixed, schema-qualified lookup for successful vintages. The archive table has no direct reader grant. This limits database privileges while allowing historical public evidence to be read.

45. **What if ingestion commits halfway through a request?** PostgreSQL uses a repeatable-read transaction and SQLite begins a read transaction explicitly. A vintage holds both the data and batch metadata. The browser checks dependent response digests against the overview. Separate live requests can still straddle a refresh, so pin the archive for repeat work.

46. **Why can two digests describe identical numbers?** Canonical serialization includes collection metadata. backend/vintages.py compares observation keys and values separately. A timestamp update can change the digest with zero revised observations.

47. **Why is a citation insufficient?** A correct reference could accompany the wrong number or a reversed comparison. backend/claims.py rebuilds the typed value from the requested observations. backend/schemas.py validates claim inputs and canonical prose. This protects the bounded templates and still depends on correct source data and formulas.

48. **What does the language model control?** Only the ordering of known IDs. A timeout or non-permutation returns the deterministic order. tests/test_semantics.py checks abstention and fallback. No live model or predictive language accuracy was evaluated.

49. **What does an origin ledger buy you?** It exposes training boundaries, scale denominators, selection, target and errors for each model and lead. tests/test_origins.py computes the historical table again using independent arithmetic. A reader can distinguish a mean of task RMSEs from pooled RMSE.

50. **How do you avoid calibration leakage?** In scripts/origins.py the last selection target precedes the first calibration target, which in turn belongs to a block ending before evaluation. Splitting by origin alone would allow long paths to overlap. Each seasonal denominator uses the training prefix only.

51. **Did model selection win?** [Both retrospective blocks](MODEL_EVALUATION.md) favored fixed smoothing on mean dollar MAE. Changing production after examining the holdouts would spend that evidence twice. The frozen prospective protocol is the next comparison.

52. **When is a narrower band suspect?** Check its lead-specific coverage and actual origin count. A narrow band missing many observations may be misleading. The production annual horizon has one complete test origin. Dependent overlapping paths undermine independent-trial calculations.

53. **What did the anomaly benchmark change?** The first fixture missed a year-ago comparator for a spike. An eligibility assertion caught it. The corrected fixture keeps missing dates outside the required event comparisons. Isolation Forest added quiet alerts without additional detected events in this experiment, so it remains exploratory.

54. **Can the risk rank inform underwriting?** It can prompt questions about currency exposure or inflation. The formula has no borrower, default, policy or recovery labels. An FX hedge can reduce modeled cash-flow sensitivity without reducing buyer nonpayment risk.

55. **Why can changing comparison membership affect scores?** The common-date intersection can move the shared year or FX sample. A missing input in latest mode also redistributes weights. Inspect dates, contributions, ties and ranges before attributing a change to the economy.

56. **What did automation actually verify?** Read [the handover](../HANDOVER_V3.md) for command results, browser scope and unexecuted infrastructure checks. Codex assisted implementation, testing and documentation. A local script run cannot establish that a hosted workflow ran.
