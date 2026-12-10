"""API key hashing and verification."""

from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identity import CallerIdentity
from app.core.config import get_settings
from app.db.models import ApiKey

settings = get_settings()


def hash_api_key(raw_key: str) -> str:
    pepper = settings.api_key_pepper.encode()
    digest = hmac.new(pepper, raw_key.encode("utf-8"), hashlib.sha256).hexdigest()
    return digest


async def authenticate_api_key(session: AsyncSession, raw_key: str | None) -> CallerIdentity | None:
    if not raw_key or not raw_key.strip():
        return None
    key_hash = hash_api_key(raw_key.strip())
    result = await session.execute(select(ApiKey).where(ApiKey.key_hash == key_hash))
    row = result.scalar_one_or_none()
    if row is None:
        return None
    now = datetime.now(UTC)
    if row.revoked_at is not None:
        return None
    if row.expires_at is not None and row.expires_at.replace(tzinfo=UTC) < now:
        return None
    return CallerIdentity(api_key_id=row.id, team=row.team, key_name=row.name)


async def ensure_demo_keys(session: AsyncSession) -> None:
    """Create evaluation keys if missing (idempotent)."""
    demo_keys = [
        ("hr_key", "hr", "HR evaluation key"),
        ("finance_key", "finance", "Finance evaluation key"),
        ("general_key", "general", "General evaluation key"),
    ]
    for raw, team, name in demo_keys:
        h = hash_api_key(raw)
        existing = await session.execute(select(ApiKey).where(ApiKey.key_hash == h))
        if existing.scalar_one_or_none() is None:
            session.add(ApiKey(name=name, key_hash=h, team=team))
    await session.commit()