#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export DATABASE_URL="${DATABASE_URL:-postgresql://castuser:castpassword@127.0.0.1:5415/castdb}"
cd "$ROOT/OpenSAMPL"
uv sync --extra collect
uv run opensampl init
# Optional: ../scripts/verify-opensampl-bootstrap.sh (same DATABASE_URL)
