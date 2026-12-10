#!/usr/bin/env python3
"""CLI wrapper for database bootstrap."""

from __future__ import annotations

import asyncio

from app.services.bootstrap_db import bootstrap_database


async def main() -> None:
    await bootstrap_database()


if __name__ == "__main__":
    asyncio.run(main())