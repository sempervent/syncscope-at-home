# Continuous NTP collect + OpenSAMPL load for the demo appliance.
FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY OpenSAMPL /app/OpenSAMPL

WORKDIR /app/OpenSAMPL
RUN uv sync --extra collect

ENV PATH="/app/OpenSAMPL/.venv/bin:$PATH"
ENV PYTHONPATH=/app/OpenSAMPL

RUN mkdir -p /var/spool/ntp-snapshots /etc/ntp-ingest

COPY config/ntp-ingest.yaml /etc/ntp-ingest/config.yaml
COPY demo/ntp-ingest/ingest.py /app/ingest.py

WORKDIR /app/OpenSAMPL
CMD ["python", "/app/ingest.py"]
