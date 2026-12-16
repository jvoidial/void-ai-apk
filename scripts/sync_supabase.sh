#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SUPABASE_DB_URL:?set SUPABASE_DB_URL to the Supabase Session Pooler connection string}"
if ! command -v psql >/dev/null 2>&1; then
  echo "psql is required. Install postgresql-client, then rerun." >&2
  exit 1
fi
psql "$SUPABASE_DB_URL" -v ON_ERROR_STOP=1 -f supabase/schema.sql
psql "$SUPABASE_DB_URL" -v ON_ERROR_STOP=1 -f supabase/legal_acceptances.sql
test "$(psql "$SUPABASE_DB_URL" -tAc "select to_regclass('public.voidai_legal_acceptances') is not null")" = "t"
echo "Supabase schema synced, including legal acceptance evidence."
