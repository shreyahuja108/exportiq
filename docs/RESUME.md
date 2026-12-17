# ExportIQ

- Built transactional ingestion for [8,959 observations from three public sources](../data/README.md), with coverage validation, read-only archive replay and revision detection on SQLite and PostgreSQL.
- Evaluated four trade models across [two retrospective blocks](MODEL_EVALUATION.md) with separate selection and calibration, training-only scaled errors and reproducible forecast ledgers.
- Delivered a React dashboard and 20 FastAPI endpoints with evidence-checked reports and risk sensitivity analysis, [verified through 18 Chromium workflows on each database](../HANDOVER_V3.md).
