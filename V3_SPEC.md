# ExportIQ V3 — Engineering Specification

## 1. Mission

Transform ExportIQ into a reliable, reproducible, statistically defensible and evidence-driven export decision intelligence platform.

Prioritize analytical correctness, data integrity, trustworthy AI, reproducibility, maintainability and coherent decision-support functionality.

Preserve the existing modular architecture and all correctly functioning capabilities.

This specification authorizes autonomous implementation of all phases defined below.

Proceed through phases sequentially. Do not request routine approval between phases when acceptance criteria are satisfied.

## 2. Baseline and repository protection

- Baseline commit: `afadd22`.
- Implementation branch: `development/v3`.
- Preserve `development/v2`, `backup/v2-pre-audit` and `main`.
- Read existing AGENTS.md and relevant documentation before implementation.
- Inspect the current working tree.
- Preserve existing user changes.
- Record the starting commit and verification results.
- Preserve V2 evaluation artifacts as historical benchmarks.
- Use isolated databases and test environments.
- Do not expose secrets or credentials.
- Do not modify unrelated repositories or files outside the authorized workspace.
- Do not perform destructive Git operations.
- Do not push, merge into main, publish, or deploy without separate authorization.

The existing technical audit established:

- 12 application views.
- 17 API endpoints.
- 8,959 institutional observations.
- 90 passing Python tests.
- 10 passing Chromium workflows on SQLite.
- 10 passing Chromium workflows on PostgreSQL.
- Successful HTTP smoke verification on both databases.
- Successful frontend lint and production build.
- Reproducible forecasting and anomaly evaluation artifacts.
- No findings in the executed dependency audits and secret scan.

Treat these as baseline results to preserve or improve, not as guarantees about the final implementation.

## 3. Autonomous execution requirements

You are authorized to:

- Inspect and modify relevant repository files.
- Implement frontend, backend, database, analytical and documentation improvements.
- Create and update tests.
- Execute local development commands.
- Start and stop isolated development services.
- Run existing verification workflows.
- Create temporary test databases.
- Regenerate analytical artifacts.
- Perform controlled network retrieval where necessary for verification.
- Create local Git checkpoints on development/v3.
- Diagnose failures and implement appropriate corrections.

Work independently through the entire specification.

Do not stop merely because a command fails. Investigate, correct and retry when appropriate.

Do not introduce new dependencies without demonstrating their necessity.

Never bypass a failing acceptance test simply to complete a phase.

If an issue cannot be resolved safely, preserve the last verified state, document the blocker and continue with independent work that does not depend on the unresolved issue.

Never fabricate successful tests, analytical results, institutional revisions, security guarantees or deployment outcomes.

## 4. Phase 1 — Analytical safety and data integrity

### 4.1 Protect historical coverage during ingestion

Confirmed issue D01:

A truncated candidate containing 26 trade observations successfully replaced 4,004 valid active trade observations.

Implement source-specific candidate validation before activation.

Requirements:

- Per-series minimum historical coverage.
- Calendar continuity validation.
- Required market and metric coverage.
- Common national import and export periods.
- Active-versus-candidate coverage comparison.
- Detection of unexpected historical removals.
- Source-specific handling of legitimate rolling windows.
- Explicit handling of legitimate corrections and additions.
- Transactional rejection of invalid candidates.
- Useful, non-sensitive quality failure records.
- Preservation of the active dataset when candidate validation fails.

Do not impose identical retention rules on monthly trade, annual macroeconomic indicators and rolling FX observations.

Preserve atomic activation and existing recovery mechanisms.

Acceptance criteria:

- The previously reproduced truncated trade candidate is rejected.
- All valid prior active observations remain unchanged.
- Disjoint calendars cannot be activated as usable trade history.
- Legitimate rolling FX replacement succeeds.
- Valid additions and revisions are supported.
- Repeat ingestion remains idempotent.
- Failed activation preserves previous data.
- Regression tests cover additions, removals, gaps, corrections and rollback.

### 4.2 Correct readiness and liveness

Confirmed issue D02:

The system can report healthy readiness while the analytical dashboard has no usable timeline.

Implement shared usable-data criteria between ingestion activation and application readiness.

Separate:

- Process liveness.
- Database connectivity.
- Analytical readiness.
- Data freshness.

A usable but stale dataset should be distinguishable from an unusable dataset.

Acceptance criteria:

- Empty and disjoint national calendars fail readiness.
- Missing required analytical data is reported explicitly.
- Valid datasets remain ready.
- Stale but usable datasets display appropriate warnings.
- Liveness does not incorrectly depend on analytical completeness.
- Smoke tests and deployment health checks use the correct semantics.

### 4.3 Enforce analyst intent

Confirmed issue A01:

Unsupported requests can return unrelated facts because of keyword selection and silent defaults.

Implement deterministic intent resolution that recognizes:

- Market and geographic references.
- Indicator and analytical target.
- Import versus export flows.
- Explicit periods and years.
- Historical versus current analysis.
- Forecast horizons.
- Multiple requested indicators.
- Multiple requested flows.
- Conflicting or ambiguous context.
- Unsupported operations.

Do not silently substitute an available analytical target for an unsupported one.

Examples requiring explicit handling:

- Population forecasting.
- Requests about a different country from the selected country.
- Historical GDP requests.
- One-year forecasts.
- Requests containing both imports and exports.
- Unsupported periods.
- Requests that lack sufficient evidence.
- Injection-like instructions.

If a request is unsupported, explain the limitation. If ambiguous, request clarification or present supported options.

Retain deterministic offline functionality.

Acceptance criteria:

- Population forecasting does not trigger trade forecasting.
- Incorrect geographic substitutions cannot occur silently.
- Explicit one-year requests are correctly interpreted or rejected.
- Multiple-flow requests are correctly handled or clarified.
- Historical requests cannot silently return current observations.
- Supported paraphrases remain functional.
- Unsupported requests receive explicit limitations.

### 4.4 Implement semantic evidence verification

Confirmed issue A02:

Existing citation validation can accept semantically false prose when citation identifiers remain structurally valid.

Preserve the existing restricted LLM ranking architecture.

Do not expand provider authority into unrestricted economic narrative generation.

Implement typed analytical claims containing applicable fields:

- Claim identifier.
- Claim kind.
- Canonical market or entity.
- Canonical indicator.
- Observation period.
- Numerical value before presentation rounding.
- Canonical unit.
- Direction of change.
- Comparison reference.
- Source evidence identifiers.
- Calculation method.
- Method version.
- Data vintage.
- Relevant assumptions.
- Relevant limitations.

Validate observed claims against actual source records.

Recompute derived claims using verified underlying evidence.

Validate comparison direction, magnitude, dates, units and entities.

Forecast claims must reference the correct model, horizon, origin, vintage and uncertainty limitations.

Render economic prose only from validated claims and bounded deterministic interpretation rules.

Do not infer unsupported causation.

Do not produce unsupported investment, credit, insurance or market-entry recommendations.

On validation failure:

- Reject or suppress the invalid claim.
- Preserve independently valid evidence.
- Communicate the limitation.
- Log a non-sensitive failure reason.
- Retain deterministic fallback.

Preserve existing API contracts where practical through backward-compatible additions.

Acceptance criteria:

- Mutated market identifiers are rejected.
- Incorrect periods are rejected.
- Incorrect numerical values are rejected.
- Wrong units and conversions are rejected.
- Reversed trends are rejected.
- Incorrect comparison references are rejected.
- Invented evidence identifiers are rejected.
- Correct citation identifiers cannot legitimize false analytical claims.
- Missing denominators produce unavailable results instead of invented values.
- Existing deterministic reports remain functional.

Create a reproducible golden-fixture evaluation corpus.

Measure:

- Numerical claim correctness.
- Entity correctness.
- Temporal correctness.
- Unit correctness.
- Comparison-direction correctness.
- Citation correctness.
- Vintage correctness.
- Unsupported claim rate.
- Explicit abstention on defined unsupported requests.
- Deterministic fallback success under simulated provider failure.

Require all defined golden-fixture correctness checks to pass.

Do not describe fixture pass rates as independently established generalization or universal hallucination prevention.

### 4.5 Communicate forecast uncertainty

Confirmed issue F01:

The V2 nominal interval target is 90%, while realized mean historical coverage is 67.81%.

Make uncertainty limitations visible wherever forecasts are presented.

Display:

- Nominal interval target.
- Realized historical coverage.
- Evaluation origin count.
- Forecast horizon.
- Experimental status.
- Relevant calibration limitations.

Where evidence is inadequate, describe bands as historical error bands rather than guaranteed calibrated prediction intervals.

Apply consistent terminology across the API, forecasting UI, analyst and documentation.

Acceptance criteria:

- Low historical coverage is prominently visible.
- Nominal and realized coverage are clearly distinguished.
- A single annual evaluation origin is disclosed.
- Forecast presentation does not imply guaranteed future coverage.
- Existing forecast functionality remains operational.

### Phase 1 gate

Every P0 issue must have:

- A reproducing test.
- A verified correction.
- A regression test.
- Documented acceptance evidence.

Run the relevant existing and new backend, frontend and integration tests before proceeding.

## 5. Phase 2 — Historical reproducibility and data provenance

### 5.1 Read-only vintage analysis

Implement historical analysis against archived datasets without replacing active observations.

Preserve existing compressed archives and integrity digests.

Requirements:

- Active-vintage identification.
- Archive resolver.
- Nonmutating historical reads.
- Explicit vintage selection.
- Archive integrity verification.
- Consistent vintage context across analytical operations.
- Calculation method version.
- Recorded analysis parameters.
- Explicit unavailable-history behavior.
- Backward-compatible database migrations.
- Appropriate read-only database permissions.

Avoid mixed active/archive reads within a single analytical result.

Historical analysis must distinguish observation dates from actual publication or collection availability.

Do not claim point-in-time historical knowledge when historical releases were never collected.

### 5.2 Economic revision detection

Distinguish economic changes from metadata changes.

Compare observations by canonical market, indicator and period.

Classify:

- Added observations.
- Removed observations.
- Revised numerical values.
- Unchanged observations.
- Metadata-only differences.

A changed archive digest must not automatically imply an economic revision.

Acceptance criteria:

- Metadata-only refresh produces zero economic revisions.
- One changed value produces exactly one identified revision.
- Additions and removals are classified correctly.
- Corrupted archives fail integrity checks.
- Unknown vintages return explicit errors.
- Historical reads leave active data unchanged.
- An earlier report can be reconstructed after a later refresh.

No genuine institutional revision was found in the inspected V2 stores.

Use clearly labelled synthetic revisions to demonstrate functionality when real historical revisions are unavailable.

Never fabricate publisher revisions.

### 5.3 Persist forecast-origin evidence

Extend the evaluation framework to retain individual forecast records.

Include:

- Market.
- Flow.
- Model.
- Forecast origin.
- Lead.
- Target period.
- Training start and end.
- Training sample size.
- Observed value.
- Predicted value.
- Signed residual.
- Absolute error.
- Squared error.
- Training-derived scaling factor.
- Interval bounds.
- Model-selection status.
- Data vintage.
- Method version.

Preserve historical V2 aggregate evaluation artifacts.

Ensure the origin-level evidence can reconstruct original aggregate results within documented precision.

Acceptance criteria:

- Forecast target dates and lead values are correct.
- Training prefixes contain no future observations.
- Residual signs are correct.
- Aggregate metrics can be independently reconstructed.
- Artifacts regenerate reproducibly.
- Artifact metadata identifies the exact dataset and methodology.

### 5.4 Database-specific integrity

Strengthen integration tests on both SQLite and PostgreSQL.

Cover:

- Fresh startup.
- Legacy migrations.
- Repeated migrations.
- Foreign-key enforcement.
- Archive integrity.
- Archive update/delete protection.
- Failed activation.
- Transaction rollback.
- Writer contention.
- Reader permissions.
- Historical queries.
- Concurrent archive reads where feasible.

Inspect existing storage constraints and add portable integrity protections where justified.

Do not weaken reader-role restrictions to make historical access convenient.

### Phase 2 gate

A reviewer must be able to reconstruct a historical analytical result using recorded evidence, vintage, method version and parameters without replacing the current dataset.

Both databases must pass applicable migration and data-integrity verification.

## 6. Phase 3 — Statistical evaluation

### 6.1 Preserve the V2 benchmark

Retain the original forecasting evaluation as an immutable historical reference.

Baseline findings:

- 60 lower-MAE comparisons.
- One tied comparison.
- 11 higher-MAE comparisons.
- 72 market-flow-horizon tasks.
- 24 monthly trade series.
- 154 observations per series.
- Mean seasonal-naive MAE: CAD 876.74 million.
- Mean validation-selected MAE: CAD 590.93 million.
- Mean fixed exponential-smoothing MAE: CAD 502.14 million.
- Mean realized interval coverage: 67.81%.
- Nominal interval target: 90%.

These figures are retrospective evaluation results.

The baseline win proportion is not forecast accuracy.

Mean task metrics must not be confused with pooled observation-level metrics.

### 6.2 Improve forecasting metrics

Implement and validate:

- MAE.
- RMSE.
- MAPE with appropriate unavailable-value handling.
- MASE.
- RMSSE.
- Baseline-relative MAE.
- Per-market results.
- Per-flow results.
- Per-model results.
- Per-horizon results.
- Per-lead results.
- Interval coverage.
- Interval width.
- Model selection frequency.
- Failure-case summaries.

Calculate scaled-error denominators from the appropriate training prefix only.

Handle zero scaling denominators explicitly.

Retain seasonal naive and fixed exponential smoothing as permanent comparators.

Do not claim that model selection outperforms smoothing when the evidence does not support it.

Investigate whether simpler selection rules provide equivalent or better performance, without selecting a new strategy solely because it wins the already inspected holdout.

### 6.3 Improve calibration methodology

Separate chronological periods for:

- Model selection.
- Calibration.
- Evaluation.

Assess:

- Available calibration sample size.
- Horizon-specific error behavior.
- Lead-specific coverage.
- Scale-adjusted residuals.
- Interval width.
- Changes in error behavior across periods.
- Sensitivity to extreme observations.

Avoid unsupported independence assumptions.

Do not apply naive binomial intervals or independent-sample significance tests to dependent comparisons.

If an appropriate dependence-aware method cannot be supported by available observations, use descriptive evidence and explicit limitations.

Evaluate multiple retrospective blocks when feasible.

These blocks remain retrospective evidence.

Define and record an untouched prospective evaluation protocol for genuinely future observations.

Do not fabricate prospective results or claim that improved future performance has already been established.

### 6.4 Anomaly detector benchmarking

Preserve existing MAD and Isolation Forest implementations while evaluating their incremental value.

Implement a reproducible synthetic injection benchmark covering:

- Multiple random seeds.
- Multiple volatility regimes.
- Seasonal patterns.
- Trends.
- Positive and negative anomalies.
- Temporary spikes.
- Sustained deviations.
- Multiple anomaly magnitudes.
- Missing observations.
- Extreme historical comparators.
- Zero-MAD cases.

Compare detectors on common eligible periods.

Measure:

- Injected-event detection.
- Detection delay.
- Flagged duration.
- Quiet-period alert burden.
- Incremental detected events.
- Incremental alerts.
- Cold runtime.
- Warm runtime.

Retain clearly identified real historical examples where useful.

Do not automatically attribute anomalous observations to a particular economic cause.

Do not describe quiet-period flag rates as measured false-positive rates without reliable ground-truth labels.

Keep Isolation Forest exploratory unless incremental value is supported.

Do not add additional anomaly models.

### Phase 3 gate

Require:

- Known-answer metric tests.
- Training-only scaling tests.
- Zero-denominator handling.
- Chronological separation tests.
- Forecast leakage tests.
- Reproducible origin-level artifacts.
- Baseline comparison evidence.
- Calibration coverage and width evidence.
- Reproducible anomaly benchmark results.
- Explicit statistical limitations.

Preserve both historical and updated methodology versions.

## 7. Phase 4 — Explainable decision intelligence

### 7.1 Risk methodology and sensitivity

Preserve the existing risk formula as a versioned heuristic baseline.

The current score combines:

- Real GDP growth.
- Absolute CPI inflation.
- Historical FX volatility.

Do not present this composite as a validated credit rating, probability of default, sovereign risk rating, expected loss estimate or market-entry recommendation.

Expose:

- Input values.
- Input observation periods.
- Original weights.
- Effective weights.
- Missing factors.
- Normalization.
- Indicator caps.
- Individual contributions.
- Dominant risk components.
- Relevant economic assumptions.
- Methodology limitations.

Document the implications of:

- Growth thresholds.
- Inflation symmetry.
- A zero-inflation optimum.
- FX volatility assumptions.
- Mixed publication periods.
- Missing-factor renormalization.
- Indicator overlap and possible double counting.

Implement deterministic alternative weighting scenarios.

Display:

- Rank changes.
- Rank ranges.
- Score changes.
- Dominant contributors.
- Rank ties.
- Ranking instability.

Include a common-period comparison mode where supported.

Warn or suppress comparisons that lack sufficient aligned information.

Acceptance criteria:

- Original default scores remain reproducible.
- Proportional weight scaling preserves equivalent scores.
- All-zero weights are rejected.
- Missing factors are handled transparently.
- Rank ties use consistent rules.
- Rank changes can be explained through assumptions and observations.
- Mixed-period comparisons are clearly identified.

### 7.2 Unify dated observations

Implement shared metric-specific date resolution.

Ensure the same market, indicator, period and vintage refer to consistent evidence across applicable views.

Distinguish:

- Latest-per-series analysis.
- Common-period comparisons.
- Historical vintage analysis.

Correct discrepancies caused by selecting the export month for import observations.

Display collection age separately from observation age.

Show source-aware freshness and calendar coverage.

Do not hide stale sources behind a more recent global ingestion timestamp.

### 7.3 Improve workflow coherence

Connect existing analytical capabilities into coherent investigations.

Preserve and propagate applicable context:

- Selected market.
- Trade period.
- Data vintage.
- Analysis mode.
- Risk weights.
- Scenario assumptions.
- Relevant forecast settings.

Support a traceable workflow from market discovery through historical analysis, comparison, risk sensitivity, scenario evaluation and evidence-linked reporting.

Clearly communicate when a view uses different periods or assumptions.

Improve export and report metadata so results remain interpretable outside the application.

Do not introduce unsupported optimization or product-level trade recommendations.

### 7.4 Analytical visualizations

Improve visual accuracy rather than performing an unnecessary cosmetic redesign.

Requirements:

- Zero-centered diverging displays for signed metrics.
- Appropriate positive bars for nonnegative quantities.
- Visible calendar gaps.
- Consistent units.
- Clear observation dates.
- Accurate concentration denominators.
- Distinction between tracked-market HHI and national export shares.
- Visible risk comparability warnings.
- Forecast sample counts and uncertainty disclosures.
- Separate anomaly detector contributions.

Preserve responsive layout, loading states, error states and existing accessibility controls.

### 7.5 Scenario transparency

Preserve verified reciprocal FX stress arithmetic and portfolio concentration calculations.

Document:

- Currency quote convention.
- Exposure assumptions.
- Hedge assumptions.
- Perfect and costless hedge simplification.
- Cash-flow assumptions.
- Concentration versus actual economic loss.
- Limitations of aggregate trade data.

Do not imply that lower concentration necessarily means lower losses.

Do not present the allocation simulator as an optimization engine.

### Phase 4 gate

A reviewer must be able to follow a market through applicable analytical views, reproduce the associated evidence, identify assumptions and explain why results change.

Risk, FX, concentration and diversification known-answer tests must continue passing.

## 8. Phase 5 — Engineering assurance

### 8.1 Verification and CI

Extend existing CI and local verification workflows.

Require:

- Python dependency consistency.
- Ruff lint.
- Ruff formatting.
- Complete Python test suite.
- TypeScript validation.
- Frontend lint.
- Production frontend build.
- SQLite HTTP smoke verification.
- PostgreSQL HTTP smoke verification.
- SQLite browser workflows.
- PostgreSQL browser workflows.
- Applicable database-specific integration tests.
- Forecast evaluation artifact regeneration.
- Anomaly evaluation artifact regeneration.
- Semantic-claim evaluation.
- Dependency vulnerability audits.
- Secret scanning.
- Git diff checks.

Add diagnostics artifact comparisons to CI.

Ensure integration services are cleaned up when tests fail.

Preserve application data and avoid destructive cleanup.

Verify the complete Docker Compose stack and reader-role deployment if the environment supports safe isolated execution.

Report unverified checks explicitly.

Do not equate local CI-compatible verification with executed hosted GitHub Actions.

### 8.2 Frontend assurance

Extend browser coverage for:

- Historical vintage selection.
- Unsupported analyst requests.
- Correct semantic evidence display.
- Forecast coverage warnings.
- Risk ranking sensitivity.
- Consistent navigation context.
- Signed visualizations.
- Missing-period handling.
- Source freshness.
- Responsive workflows.
- Keyboard navigation.
- Downloaded CSV contents matching corresponding API values.

Do not claim formal accessibility compliance without appropriate verification.

### 8.3 Source attribution

Expose metric-specific source links using verified source metadata.

Ensure users can identify the exact institutional indicator or series behind an observation.

Do not invent source URLs or historical publication metadata.

### 8.4 Performance

Measure representative workloads before introducing performance changes.

Only optimize when:

- A meaningful bottleneck is demonstrated.
- The optimization preserves analytical results.
- Before-and-after measurements are recorded.
- Regression tests establish output parity.

Do not introduce distributed infrastructure.

### 8.5 Security and supply chain

Maintain the existing restricted provider authority and HTTP safeguards.

Review:

- Reader-role permissions.
- Archive access.
- Request validation.
- Error responses.
- Secret handling.
- Dependency security.
- CI integrity.
- Container configuration.

Make justified, verified improvements without expanding deployment scope.

Report scanner coverage limitations.

No public deployment is authorized.

### 8.6 Documentation

Update applicable documentation:

- README.md.
- Architecture documentation.
- Data engineering documentation.
- AI architecture documentation.
- Statistical methodology.
- Model evaluation reports.
- Security documentation.
- Technical guide.
- Resume evidence.
- Technical interview documentation.
- API documentation.

Every significant quantitative claim must reference actual verification or evaluation evidence.

Distinguish:

- Historical V2 results.
- Verified V3 results.
- Retrospective experiments.
- Prospective evaluation protocols.
- Synthetic demonstrations.
- Unverified deployment assumptions.
- Known limitations.

Preserve previous handover documents as historical records.

Do not overwrite historical evidence to make V3 appear stronger.

## 9. Explicit exclusions

Do not implement:

- Additional forecasting model families.
- Deep learning forecasters.
- Additional anomaly detectors.
- Vector databases.
- Unnecessary LLM providers.
- Free-form autonomous financial narratives.
- Multi-agent orchestration.
- Microservices.
- Kubernetes.
- Streaming infrastructure.
- Unnecessary data sources.
- Unnecessary market expansion.
- Unsupported credit scoring.
- Insurance pricing models.
- Unsupported portfolio optimization.
- Public deployment.
- Artificial commercial or customer metrics.

Do not expand the project merely to increase technology count.

## 10. Development checkpoints

At the end of each phase:

1. Review changed files.
2. Verify acceptance criteria.
3. Execute relevant regression checks.
4. Record results.
5. Correct failures.
6. Confirm compatibility with existing supported workflows.
7. Document remaining limitations.
8. Create a descriptive local Git checkpoint on development/v3 when verification succeeds.

Keep checkpoints logically separated and reviewable.

Do not commit credentials, temporary databases, caches, raw logs or unrelated user files.

Continue automatically to the next phase when its dependencies and acceptance criteria are satisfied.

If a phase is blocked, do not misrepresent it as complete.

## 11. Final full-system verification

After implementation, execute all feasible verification commands against the final candidate.

Compare the final system with the afadd22 baseline.

Verify:

- Preservation of valid historical data.
- Correct readiness behavior.
- Correct analyst intent.
- Semantic claim verification.
- Read-only vintage analysis.
- Revision classification.
- Forecast-origin evidence.
- Statistical evaluation.
- Risk sensitivity.
- Anomaly benchmarking.
- Database integrity.
- Existing and new analytical workflows.
- Frontend functionality.
- Security checks.
- Reproducible artifacts.
- Documentation accuracy.

Record exact commands, test counts, outcomes and environment limitations.

Do not report a check as passing unless it was executed successfully.

## 12. Required final deliverables

Create `HANDOVER_V3.md` containing:

1. Executive engineering summary.
2. Starting and final repository state.
3. Completed implementation phases.
4. Exact changes by subsystem.
5. P0 issue resolution evidence.
6. Remaining issues and limitations.
7. Updated architecture.
8. Data engineering improvements.
9. Historical reproducibility demonstration.
10. Semantic claim evaluation results.
11. Forecasting methodology and evaluation results.
12. Anomaly benchmark results.
13. Risk sensitivity and comparability improvements.
14. Updated application workflows.
15. Complete verification matrix.
16. SQLite and PostgreSQL results.
17. Security audit results and limitations.
18. V2-versus-V3 comparison.
19. New and modified API contracts.
20. Database migration details.
21. Local application startup instructions.
22. Reproducible evaluation instructions.
23. Git checkpoint history.
24. Rollback instructions.
25. Remaining recommended engineering work.

Also update the technical interview preparation document with implementation-specific explanations, relevant code references, methodology, trade-offs and limitations.

Update resume evidence using only verified final results.

## 13. Definition of done

V3 is complete only when:

- All confirmed P0 issues are corrected and tested.
- Implemented P1 improvements satisfy their documented acceptance criteria.
- Historical V2 evidence remains preserved.
- New analytical results are reproducible.
- Consequential claims are bound to appropriate evidence and assumptions.
- Supported workflows remain functional.
- Applicable regression checks pass.
- Remaining limitations are explicit.
- The final handover accurately reflects the implementation.

Prioritize correctness over completion claims.

Proceed autonomously through the authorized implementation scope. Diagnose and resolve failures. Preserve verified functionality. Produce the final engineering handover after completing all feasible acceptance gates.

Begin implementation.
