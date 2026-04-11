#!/usr/bin/env python3
"""Continuous NTP snapshot collection and OpenSAMPL load (demo appliance)."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import yaml
from loguru import logger
from sqlalchemy import create_engine, text


def _wait_for_db(url: str, attempts: int = 60, delay: float = 2.0) -> None:
    for i in range(attempts):
        try:
            eng = create_engine(url)
            with eng.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database is reachable")
            return
        except Exception as e:
            logger.warning("Waiting for database ({} / {}): {}", i + 1, attempts, e)
            time.sleep(delay)
    logger.error("Database did not become reachable in time")
    raise SystemExit(1)


def _load_cfg(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def main() -> None:
    os.chdir("/app/OpenSAMPL")
    sys.path.insert(0, "/app/OpenSAMPL")

    cfg_path = Path(os.environ.get("NTP_INGEST_CONFIG", "/etc/ntp-ingest/config.yaml"))
    cfg = _load_cfg(cfg_path)

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL is required")
        raise SystemExit(1)

    _wait_for_db(db_url)

    from opensampl.load_data import create_new_tables

    logger.info("Running OpenSAMPL schema + bootstrap")
    create_new_tables()

    interval = float(cfg.get("interval_seconds", 60))
    spool = Path(cfg.get("spool_dir", "/var/spool/ntp-snapshots"))
    spool.mkdir(parents=True, exist_ok=True)

    targets = [t for t in cfg.get("targets", []) if t.get("enabled", True)]

    from opensampl.collect.ntp_snapshot import write_snapshot
    from opensampl.vendors.ntp import NtpProbe
    from opensampl.vendors.ntp_remote import query_ntp_server

    archive_dir = Path(os.environ.get("NTP_INGEST_ARCHIVE", "/tmp/ntp-ingest-archive"))
    archive_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Starting ingest loop: {} targets, interval {}s", len(targets), interval)

    while True:
        cycle_start = time.time()
        for t in targets:
            tid = t.get("id", "?")
            try:
                host = t["host"]
                port = int(t.get("port", 123))
                timeout = float(t.get("timeout_seconds", 3.0))
                geo = t.get("geolocation")
                doc = query_ntp_server(
                    host,
                    port=port,
                    timeout=timeout,
                    probe_id=t.get("probe_id"),
                    probe_ip=t.get("probe_ip"),
                    probe_name=t.get("probe_name"),
                    geo_override=geo if isinstance(geo, dict) else None,
                )
                snap_path = write_snapshot(doc, spool)
                logger.info("Collected {} -> {}", tid, snap_path)
                NtpProbe.process_single_file(
                    Path(snap_path),
                    metadata=True,
                    time_data=True,
                    archive_dir=archive_dir,
                    no_archive=True,
                )
                logger.info("Loaded {} OK", tid)
            except Exception as e:
                logger.warning("Target {} failed: {}", tid, e)

        elapsed = time.time() - cycle_start
        sleep_for = max(0.0, interval - elapsed)
        if sleep_for > 0:
            time.sleep(sleep_for)


if __name__ == "__main__":
    main()
