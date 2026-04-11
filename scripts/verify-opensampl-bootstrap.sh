#!/usr/bin/env bash
# Print row counts and key seeded names after `opensampl init` (or any bootstrap).
set -euo pipefail
: "${DATABASE_URL:?Set DATABASE_URL (e.g. postgresql://castuser:castpassword@127.0.0.1:5415/castdb)}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SQL=$(cat <<'SQL'
\x off
SELECT 'reference_type' AS table_name, count(*)::bigint AS n FROM castdb.reference_type
UNION ALL SELECT 'reference', count(*) FROM castdb.reference
UNION ALL SELECT 'metric_type', count(*) FROM castdb.metric_type
UNION ALL SELECT 'defaults', count(*) FROM castdb.defaults;

SELECT name FROM castdb.reference_type ORDER BY name;
SELECT name FROM castdb.metric_type WHERE name IN ('UNKNOWN', 'NTP Delay', 'Phase Offset') ORDER BY name;
SELECT table_name, uuid FROM castdb.defaults ORDER BY table_name;
SQL
)
if command -v psql >/dev/null 2>&1; then
  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 <<<"$SQL"
else
  # No local psql: use the demo Postgres container if compose is running.
  docker compose -f "$ROOT/docker-compose.yaml" exec -T db psql -U "${POSTGRES_USER:-castuser}" -d "${POSTGRES_DB:-castdb}" -v ON_ERROR_STOP=1 <<<"$SQL"
fi
