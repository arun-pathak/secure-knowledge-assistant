"""Background database bootstrap state."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

_bootstrap_ready = asyncio.Event()
_bootstrap_lock = asyncio.Lock()
_bootstrap_task: asyncio.Task[None] | None = None


@dataclass
class BootstrapStatus:
    ready: bool = False
    starting: bool = False
    error: str | None = None


status = BootstrapStatus()


def is_ready() -> bool:
    return status.ready


async def wait_until_ready(timeout: float | None = None) -> None:
    if status.ready:
        return
    await asyncio.wait_for(_bootstrap_ready.wait(), timeout=timeout)


async def ensure_bootstrap_task() -> None:
    global _bootstrap_task
    async with _bootstrap_lock:
        if _bootstrap_task is not None and not _bootstrap_task.done():
            return
        if status.ready:
            return
        status.starting = True
        _bootstrap_task = asyncio.create_task(_run_bootstrap())


async def _run_bootstrap() -> None:
    from app.services.bootstrap_db import bootstrap_database

    try:
        await bootstrap_database()
        status.ready = True
        status.error = None
    except Exception as exc:  # noqa: BLE001
        status.error = str(exc)
        raise
    finally:
        status.starting = False
        _bootstrap_ready.set()