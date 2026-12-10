#!/usr/bin/env python3
"""Wait until PostgreSQL accepts connections."""

from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Ensure Compose-provided env wins over any stray files before settings load.
os.environ.setdefault("RUNNING_IN_DOCKER", "1")

from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.core.config import get_settings  # noqa: E402


async def main() -> None:
    get_settings.cache_clear()
    settings = get_settings()
    host = urlparse(settings.database_url.replace("+asyncpg", "")).hostname or "?"
    print(f"Waiting for database at host={host!r} ...", flush=True)

    deadline = time.monotonic() + 300
    last_err: str | None = None
    while time.monotonic() < deadline:
        engine = create_async_engine(settings.database_url)
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            print("Database is ready.", flush=True)
            await engine.dispose()
            return
        except Exception as exc:  # noqa: BLE001
            last_err = str(exc)
            await engine.dispose()
            await asyncio.sleep(3)
    raise SystemExit(
        f"Database not ready after 300s (host={host!r}): {last_err}\n"
        "Ensure the db service is running: sudo docker compose ps"
    )


if __name__ == "__main__":
    asyncio.run(main())