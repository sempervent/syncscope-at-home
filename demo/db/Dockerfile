# Debian Bookworm + PostgreSQL 16 + PostGIS + TimescaleDB for OpenSAMPL (geoalchemy2 Geometry + hypertables).
#
# Alpine note: timescale/timescaledb:latest-pg16 is Alpine-based; `apk add postgis` installs
# extension files for a different PostgreSQL major (e.g. 18), so CREATE EXTENSION postgis fails
# against the bundled server. A coherent single-major image requires Debian/apt here.

FROM postgres:16-bookworm

USER root

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        gnupg \
        lsb-release \
        wget \
        postgresql-16-postgis-3 \
        postgresql-16-postgis-3-scripts; \
    echo "deb https://packagecloud.io/timescale/timescaledb/debian/ bookworm main" \
        > /etc/apt/sources.list.d/timescaledb.list; \
    wget -qO- https://packagecloud.io/timescale/timescaledb/gpgkey \
        | gpg --dearmor -o /etc/apt/trusted.gpg.d/timescaledb.gpg; \
    apt-get update; \
    apt-get install -y --no-install-recommends timescaledb-2-postgresql-16; \
    rm -rf /var/lib/apt/lists/*

COPY initdb/ /docker-entrypoint-initdb.d/

USER postgres

# TimescaleDB must be preloaded before CREATE EXTENSION (init SQL runs after initdb).
CMD ["postgres", "-c", "shared_preload_libraries=timescaledb"]
