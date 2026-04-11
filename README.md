# syncscope-at-home

Demonstration scaffold for **NTP** timing collection and visualization using the [OpenSAMPL](https://github.com/ORNL/OpenSAMPL) submodule (`./OpenSAMPL`). Application code for the NTP vendor lives in the submodule on branch `feature/ntp-probe-addition`.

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

This builds the reusable **mock NTP** image (`syncscope-mock-ntp:local`) for `linux/amd64` and `linux/arm64`.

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

- **TimescaleDB** on `localhost:5415`
- **Grafana** on [http://localhost:3015](http://localhost:3015) (admin password from `GF_SECURITY_ADMIN_PASSWORD`)
- Three **mock NTP** UDP services on host ports **10123**, **10124**, **10125** (lab-only high ports; production NTP normally uses UDP **123**)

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

Open **Timing → NTP probes** (or search dashboards for `ntp-opensampl`). Select NTP probes in the variable; panels chart phase offset, jitter, stratum, and sync health from `castdb.probe_data`.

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
