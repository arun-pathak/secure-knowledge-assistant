#!/bin/sh
set -e
cd /app
python scripts/wait_for_db.py
exec uvicorn app.main:app --host 0.0.0.0 --port 8000