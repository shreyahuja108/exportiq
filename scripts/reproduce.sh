#!/usr/bin/env bash
set -euo pipefail
for pair in evaluate:evaluation diagnostics:diagnostics injections:injections; do
  python -m "scripts.${pair%:*}" | cmp "docs/${pair#*:}.csv" -
done
for version in v2-expanding v3-separated; do
  python -m scripts.origins "$version" | python -m scripts.compare_origins "${version%%-*}"
done
python -m scripts.statistics_v3 docs/origins_v3.csv.gz | cmp docs/statistics_v3.csv -
python -m scripts.findings
