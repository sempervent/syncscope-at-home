-- Runs once, against the database named in POSTGRES_DB (e.g. castdb).
-- Idempotent: safe if re-applied manually.

CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS postgis;
