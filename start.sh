#!/bin/sh
set -eu
if [ -z "${DATABASE_URL:-}" ] && [ ! -f data/demo_records.db ]; then
    python scripts/seed_demo.py
fi
exec python -m uvicorn app.demo_main:app --host 0.0.0.0 --port "${PORT:-8001}"
