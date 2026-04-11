# syncscope-at-home

Demonstration scaffold (“appliance”) for **NTP** timing collection and visualization using the [OpenSAMPL](https://github.com/ORNL/OpenSAMPL) submodule at `./OpenSAMPL`. Vendor parsers, collectors, and load logic live in the submodule; this repo adds Docker images, Compose wiring, and default ingest configuration.

## Prerequisites

- Git, Docker / Docker Compose, and [uv](https://docs.astral.sh/uv/) (or pip) for Python
- This repo uses SSH for the submodule URL (`git@github.com:ORNL/OpenSAMPL.git`); use HTTPS instead if you prefer

## Initialize submodules

```bash
git submodule update --init --recursive
```

## Build multi-arch demo images (optional)

```bash
docker buildx bake
```

This builds the **demo database** image (`syncscope-demo-db:local`) and the **mock NTP** image (`syncscope-mock-ntp:local`) for `linux/amd64` and `linux/arm64`.

## Configure environment

```bash
cp .env.example .env
# Edit secrets if needed
```

## Run the default stack (single Pi / laptop)

No Compose profile is required.

```bash
docker compose up -d --build
```

This starts:

- **PostgreSQL 16** on `localhost:5415`, from a **local image** ([`demo/db/Dockerfile`](demo/db/Dockerfile)) with **PostGIS** and **TimescaleDB** enabled (required for OpenSAMPL’s `geometry` columns and time-series usage)
- **Grafana** on [http://localhost:3015](http://localhost:3015) (admin password from `GF_SECURITY_ADMIN_PASSWORD`)
- **`ntp-ingest`** — waits for the DB, runs `opensampl init` (schema + bootstrap + `campus_locations` view), then loops forever: collect NTP snapshots and load them (see [`config/ntp-ingest.yaml`](config/ntp-ingest.yaml))
- Three **mock NTP** UDP services on host ports **10123**, **10124**, **10125** (lab-only high ports; production NTP normally uses UDP **123**)

### Continuous ingest (default)

The default [`config/ntp-ingest.yaml`](config/ntp-ingest.yaml) targets the mock Docker services (`mock-ntp-a`, `mock-ntp-b`) and a small set of public NTP hosts (`time.apple.com`, `time.cloudflare.com`). Edit the file to enable/disable targets or change intervals. Rebuild the `ntp-ingest` image after changing the copied config, or mount a custom file:

```bash
docker compose up -d --build
docker compose logs -f ntp-ingest
```

Geolocation runs **at metadata ingest** inside the loader (not in Grafana): **resolved IP →** [ip-api.com](http://ip-api.com) HTTP (no API key; rate-limited). Lab targets can set explicit `geolocation` in [`config/ntp-ingest.yaml`](config/ntp-ingest.yaml). Set `NTP_GEO_ENABLED=false` on the `ntp-ingest` service to skip creating `locations` rows (probes still load).

### Verify the stack

- **Postgres / extensions**: after the DB is healthy, run `./scripts/check-db-extensions.sh` — expect `postgis` and `timescaledb` in `pg_extension`, and a version from `PostGIS_Version()`.
- **Ingest**: `docker compose logs -f ntp-ingest` should show collect/load cycles without repeated fatal errors.
- **Data**: connect with the same `DATABASE_URL` as in `.env.example` and confirm rows appear in `castdb.ntp_metadata` and `castdb.probe_data` after a few minutes.

If you previously ran an older demo DB **without** PostGIS, remove the old volume and recreate the cluster: `docker compose down -v`, then `docker compose up -d --build`.

### Initialize the OpenSAMPL database schema

From the repo root (with the DB running):

```bash
export DATABASE_URL=postgresql://castuser:castpassword@127.0.0.1:5415/castdb
./scripts/init-opensampl-db.sh
```

Or manually:

```bash
cd OpenSAMPL && uv sync --extra collect && uv run opensampl init
```

## Collect NTP snapshots and load into the database

Install the collect extra (pulls in `ntplib` for remote queries):

```bash
cd OpenSAMPL
uv sync --extra collect
export DATABASE_URL=postgresql://castuser:castpassword@127.0.0.1:5415/castdb
```

**Remote** probes against the mock servers (host-published ports):

```bash
uv run opensampl-collect ntp remote --host 127.0.0.1 --port 10123 --output-dir ./ntp-out
uv run opensampl-collect ntp remote --host 127.0.0.1 --port 10124 --output-dir ./ntp-out
uv run opensampl-collect ntp remote --host 127.0.0.1 --port 10125 --output-dir ./ntp-out
```

**Load** JSON snapshots:

```bash
uv run opensampl load NTP ./ntp-out --archive-path ./archive
```

**Local host** snapshot (on a Raspberry Pi or laptop with chrony/ntp tooling):

```bash
uv run opensampl-collect ntp local --probe-id local-chrony --output-dir ./ntp-out
```

## Grafana

Open **Timing → NTP probes (NTP server reference path)** (uid `ntp-opensampl`) and **Public Geospatial and Timing (Reference)** (uid `public-geospatial-dashboard`). **“Reference”** here means the OpenSAMPL reference dimension for SQL joins and variables—not a claim of GNSS truth for this NTP-only demo. Variables use **text** UUID values aligned with `probe_metadata.uuid` (varchar). Geolocation on maps comes from **`castdb.locations` / `castdb.campus_locations`** populated at metadata ingest time—panels do not call external geo APIs. Metadata JSON may be shown in **collapsed table rows** for readability. **NTP Jitter** on remote single-packet collects uses a documented delay/dispersion **estimate**; local chrony/ntpq paths can supply **measured** jitter where available.

## Cluster profile (extra mock instance)

```bash
docker compose --profile cluster up -d --build
```

Adds `mock-ntp-c` on UDP **10126** for an additional endpoint (e.g. second node in a small Pi cluster).

## Verify healthy vs degraded mocks

- **mock-ntp-a / mock-ntp-b**: stratum **2**, modest root delay; different `OFFSET_FUDGE_S` so offsets differ on the wire (protocol-level, not physical clock drift).
- **mock-ntp-degraded**: stratum **16**, large delay, random packet drops—expect low sync health and failed or poor remote queries.

## Caveats

- **Mock NTP** returns plausible RFC 5905 replies for demos; it is not a full clock discipline implementation.
- **High UDP ports** avoid binding privileged port 123 inside generic containers; map or use host networking if you need 123 on a real system.
- **Grafana datasource** in this demo uses the same PostgreSQL user as the application (`castuser`) for simplicity.

## Suggested next steps for reviewers

- Run `pytest` in `OpenSAMPL` and bring up `docker compose` as above
- Compare with any existing work on `origin/feature/NTP-probe` if useful
- Commit and open PRs in the submodule and top-level repo as appropriate
