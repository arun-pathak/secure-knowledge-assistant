"""Safe audit logging — no secrets or restricted content."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identity import CallerIdentity
from app.db.models import AuditLog


async def write_audit(
    session: AsyncSession,
    identity: CallerIdentity | None,
    action: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    safe_meta: dict[str, Any] = {}
    if metadata:
        for k, v in metadata.items():
            if k.lower() in {"api_key", "content", "chunk_text", "raw_key"}:
                continue
            safe_meta[k] = v
    session.add(
        AuditLog(
            api_key_id=identity.api_key_id if identity else None,
            team=identity.team if identity else None,
            action=action,
            metadata_json=safe_meta,
        )
    )
    await session.commit()