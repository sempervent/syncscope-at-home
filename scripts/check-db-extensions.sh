#!/usr/bin/env bash
# Verify PostGIS + TimescaleDB in the running demo database (defaults match docker-compose / .env.example).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
: "${POSTGRES_USER:=castuser}"
: "${POSTGRES_PASSWORD:=castpassword}"
: "${POSTGRES_DB:=castdb}"
: "${PGHOST:=127.0.0.1}"
: "${PGPORT:=5415}"

run_psql() {
  if command -v psql >/dev/null 2>&1; then
    export PGPASSWORD="$POSTGRES_PASSWORD"
    echo "== Using local psql: ${POSTGRES_USER}@${PGHOST}:${PGPORT}/${POSTGRES_DB}"
    psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -h "$PGHOST" -p "$PGPORT" -d "$POSTGRES_DB" <<'SQL'
SELECT name, default_version
FROM pg_available_extensions
WHERE name IN ('postgis', 'timescaledb')
ORDER BY 1;

SELECT extname, extversion
FROM pg_extension
WHERE extname IN ('postgis', 'timescaledb')
ORDER BY 1;

SELECT PostGIS_Version() AS postgis_version;
SQL
    return
  fi
  echo "== psql not found; using: docker compose exec db"
  cd "$ROOT"
  docker compose exec -T -e PGPASSWORD="$POSTGRES_PASSWORD" db \
    psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<'SQL'
SELECT name, default_version
FROM pg_available_extensions
WHERE name IN ('postgis', 'timescaledb')
ORDER BY 1;

SELECT extname, extversion
FROM pg_extension
WHERE extname IN ('postgis', 'timescaledb')
ORDER BY 1;

SELECT PostGIS_Version() AS postgis_version;
SQL
}

run_psql
