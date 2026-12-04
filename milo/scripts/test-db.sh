#!/usr/bin/env bash
# Spins up a throwaway local Postgres 16, applies the Supabase stand-in, all migrations,
# the seed and every test file. Exits non-zero on the first failure.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PGBIN="${PGBIN:-$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)}"
WORK="$(mktemp -d)"
PORT="${PGPORT_TEST:-54329}"
RUN=()
if [ "$(id -u)" = "0" ]; then
  id milotest >/dev/null 2>&1 || useradd -M -s /bin/bash milotest
  chown milotest "$WORK"
  RUN=(runuser -u milotest --)
fi

cleanup() { "${RUN[@]}" "$PGBIN/pg_ctl" -D "$WORK/data" -m immediate stop >/dev/null 2>&1 || true; rm -rf "$WORK"; }
trap cleanup EXIT

"${RUN[@]}" "$PGBIN/initdb" -D "$WORK/data" -U postgres -A trust >/dev/null
"${RUN[@]}" "$PGBIN/pg_ctl" -D "$WORK/data" -o "-p $PORT -k $WORK -c listen_addresses=''" -l "$WORK/log" -w start >/dev/null

PSQL=("${RUN[@]}" psql -h "$WORK" -p "$PORT" -U postgres -d postgres -v ON_ERROR_STOP=1 -q -X)

echo "== Supabase stand-in"
"${PSQL[@]}" -f "$ROOT/scripts/db/supabase_stub.sql"
echo "== Migrations"
for f in "$ROOT"/supabase/migrations/*.sql; do echo "   $(basename "$f")"; "${PSQL[@]}" -f "$f"; done
echo "== Seed"
"${PSQL[@]}" -f "$ROOT/supabase/seed.sql" >/dev/null
echo "== Tests"
pass=0
for f in "$ROOT"/supabase/tests/*.sql; do
  out=$("${PSQL[@]}" -f "$f" 2>&1) || { echo "$out"; echo "FAILED in $(basename "$f")"; exit 1; }
  n=$(grep -c 'ok - ' <<<"$out" || true); pass=$((pass + n))
  { grep 'ok - ' <<<"$out" || true; } | sed 's/.*ok - /   ok  /'
done
echo "== $pass checks passed"
