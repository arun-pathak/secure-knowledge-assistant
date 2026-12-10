"""Authorized document listing and section access."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identity import CallerIdentity
from app.core.constants import RESOURCE_UNAVAILABLE_MESSAGE
from app.db.models import Chunk, Document


async def list_authorized_sources(
    session: AsyncSession, identity: CallerIdentity
) -> list[dict[str, str]]:
    allowed = identity.allowed_teams()
    stmt = (
        select(Document)
        .where(Document.searchable.is_(True), Document.team.in_(allowed))
        .order_by(Document.title)
    )
    rows = (await session.execute(stmt)).scalars().all()
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for doc in rows:
        if doc.doc_id in seen:
            continue
        seen.add(doc.doc_id)
        out.append({"doc_id": doc.doc_id, "title": doc.title, "team": doc.team, "version": doc.version})
    return out


async def get_authorized_section(
    session: AsyncSession,
    identity: CallerIdentity,
    doc_id: str,
    section_id: str,
) -> dict[str, str] | None:
    """Return section content or None (caller maps None to generic unavailable)."""
    allowed = identity.allowed_teams()
    stmt = (
        select(Chunk, Document)
        .join(Document, Chunk.document_id == Document.id)
        .where(
            Document.doc_id == doc_id,
            Chunk.section_id == section_id,
            Document.searchable.is_(True),
            Document.team.in_(allowed),
        )
        .limit(1)
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        return None
    chunk, doc = row
    return {
        "doc_id": doc.doc_id,
        "title": doc.title,
        "section_id": chunk.section_id,
        "section_title": chunk.section_title,
        "content": chunk.content,
        "version": doc.version,
    }


class SectionNotAvailableError(Exception):
    message = RESOURCE_UNAVAILABLE_MESSAGE