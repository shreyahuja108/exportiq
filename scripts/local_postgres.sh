#!/usr/bin/env bash
# Disposable private socket, peer-authenticated owner and SCRAM reader. Retain data for review.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${PGBIN:?Set PGBIN to a PostgreSQL 17 bin directory}"
mkdir -p .local
export PGDATA="$(mktemp -d "$PWD/.local/isolated.XXXXXX")"
"$PGBIN/initdb" -D "$PGDATA" --auth-local=peer --auth-host=scram-sha-256 --encoding=UTF8 --locale=C > "$PGDATA.init.log"
printf 'local all exportiq_reader scram-sha-256\n' | cat - "$PGDATA/pg_hba.conf" > "$PGDATA/test-hba.conf"
"$PGBIN/pg_ctl" -D "$PGDATA" -o "-p 55534 -k $PGDATA -c listen_addresses='' -c hba_file=$PGDATA/test-hba.conf" -l "$PGDATA/pg.log" -w start
trap '"$PGBIN/pg_ctl" -D "$PGDATA" -m fast -w stop' EXIT
export DATABASE_URL="postgresql+psycopg:///postgres?host=$PGDATA&port=55534"
export READER_PASSWORD="$(openssl rand -hex 32)"
case "${1:-}" in
  test) TEST_POSTGRES_URL="$DATABASE_URL" python -m pytest -q ;;
  browser)
    python -m pipelines.bootstrap
    export DATABASE_URL="postgresql+psycopg://exportiq_reader@/postgres?host=$PGDATA&port=55534"
    export INIT_SCHEMA=false PGPASSWORD="$READER_PASSWORD"
    unset READER_PASSWORD
    scripts/integration.sh ;;
  *) echo "Choose test or browser." >&2; exit 2 ;;
esac
