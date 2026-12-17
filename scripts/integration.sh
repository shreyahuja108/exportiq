#!/usr/bin/env bash
# Point DATABASE_URL at an isolated database. Playwright manages its own Vite process.
set -euo pipefail
: "${DATABASE_URL:?Set an isolated DATABASE_URL}"
export API_PORT="${API_PORT:-8213}" WEB_PORT="${WEB_PORT:-5213}"
origin="http://127.0.0.1:$API_PORT"
python -m uvicorn backend.main:app --host 127.0.0.1 --port "$API_PORT" --no-access-log &
api=$!
trap 'kill "$api" 2>/dev/null || true; wait "$api" || true' EXIT
for i in {1..60}; do
  kill -0 "$api"
  if curl -sf "$origin/api/ready" >/dev/null; then break; fi
  sleep 0.5
done
if [[ "${BENCHMARK:-}" == 1 ]]; then python scripts/benchmark.py "$origin"; fi
python scripts/smoke.py "$origin"
unset PGPASSWORD READER_PASSWORD DATABASE_URL POSTGRES_PASSWORD
ISOLATED_WEB=1 npm --prefix frontend test
