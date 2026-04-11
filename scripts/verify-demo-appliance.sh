#!/usr/bin/env bash
# After `docker compose up -d --build`, check NTP probes, data, and locations (geospatial join).
set -euo pipefail
: "${DATABASE_URL:?Set DATABASE_URL}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SQL=$(cat <<'SQL'
SELECT 'probe_metadata (NTP)' AS q, count(*)::bigint AS n FROM castdb.probe_metadata WHERE vendor = 'NTP';
SELECT 'probe_data (total)' AS q, count(*)::bigint AS n FROM castdb.probe_data pd
  JOIN castdb.probe_metadata pm ON pd.probe_uuid = pm.uuid WHERE pm.vendor = 'NTP';
SELECT 'locations (NTP-tagged)' AS q, count(*)::bigint AS n FROM castdb.locations l
  WHERE l.name LIKE 'NTP:%';
SELECT uuid, name, probe_id, ip_address, location_uuid FROM castdb.probe_metadata WHERE vendor = 'NTP' ORDER BY name LIMIT 20;
SELECT l.name AS location_name, ST_Y(l.geom::geometry) AS lat, ST_X(l.geom::geometry) AS lon
FROM castdb.locations l
JOIN castdb.probe_metadata pm ON pm.location_uuid = l.uuid
WHERE pm.vendor = 'NTP'
ORDER BY l.name
LIMIT 20;
SQL
)
if command -v psql >/dev/null 2>&1; then
  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 <<<"$SQL"
else
  docker compose -f "$ROOT/docker-compose.yaml" exec -T db psql -U "${POSTGRES_USER:-castuser}" -d "${POSTGRES_DB:-castdb}" -v ON_ERROR_STOP=1 <<<"$SQL"
fi
