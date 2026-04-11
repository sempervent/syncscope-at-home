# Demo database image (OpenSAMPL)

This image exists because OpenSAMPL’s ORM uses:

- **PostGIS** (`geometry` / `geoalchemy2`) — e.g. `castdb.locations`
- **TimescaleDB** — time-series expectations in the broader stack

Stock Timescale-only images often omit PostGIS, so `opensampl init` fails with `type "geometry" does not exist`.

## Base

- **PostgreSQL 16** — `postgres:16-bookworm` (Debian 12)
- **PostGIS 3** — `postgresql-16-postgis-3` (PostgreSQL APT archive, aligned with PG16)
- **TimescaleDB** — `timescaledb-2-postgresql-16` (Timescale packagecloud, Debian bookworm)

## Alpine

The common `timescale/timescaledb:latest-pg16` image is **Alpine**. Installing `postgis` via `apk` can pull extension builds for a **different** PostgreSQL major than the server in the image, so extensions do not load reliably. This build uses **Debian Bookworm** instead.

## Runtime

`CMD` passes `shared_preload_libraries=timescaledb` so `CREATE EXTENSION timescaledb` works during first-time init (`/docker-entrypoint-initdb.d`).

## Initialization

`initdb/10-opensampl-extensions.sql` creates `timescaledb` and `postgis` in the application database created from `POSTGRES_DB`.
