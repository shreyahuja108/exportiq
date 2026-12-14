#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export API_PORT="${API_PORT:-8000}"
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port "$API_PORT" --no-access-log &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
for i in {1..40}; do
    if ! kill -0 "$api" 2>/dev/null; then exit 1; fi
    if curl --silent --fail "http://127.0.0.1:$API_PORT/api/health" > /dev/null; then
        npm --prefix frontend run dev -- --host 127.0.0.1 --port "${WEB_PORT:-5173}" --strictPort
        exit
    fi
    sleep 0.5
done
echo "The API did not become ready in 20 seconds." >&2
exit 1
