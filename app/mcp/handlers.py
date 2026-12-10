"""MCP tool implementations (shared with tests)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identity import CallerIdentity
from app.core.constants import ABSTENTION_MESSAGE, RESOURCE_UNAVAILABLE_MESSAGE
from app.retrieval.hybrid import hybrid_search
from app.retrieval.sources import get_authorized_section, list_authorized_sources
from app.services.audit import write_audit


async def search_knowledge_handler(
    session: AsyncSession, identity: CallerIdentity, query: str
) -> dict:
    hits = await hybrid_search(session, identity, query, limit=8)
    await write_audit(session, identity, "mcp_search_knowledge", {"hits": len(hits)})
    return {
        "results": [
            {
                "doc_id": h.doc_id,
                "document": h.document_title,
                "section_id": h.section_id,
                "section": h.section_title,
                "excerpt": h.content[:500],
                "score": h.score,
            }
            for h in hits
        ]
    }


async def get_document_section_handler(
    session: AsyncSession, identity: CallerIdentity, doc_id: str, section_id: str
) -> dict:
    data = await get_authorized_section(session, identity, doc_id, section_id)
    await write_audit(
        session,
        identity,
        "mcp_get_document_section",
        {"doc_id": doc_id, "section_id": section_id, "found": data is not None},
    )
    if data is None:
        return {"message": RESOURCE_UNAVAILABLE_MESSAGE, "answer": ABSTENTION_MESSAGE}
    return data


async def list_sources_handler(session: AsyncSession, identity: CallerIdentity) -> dict:
    items = await list_authorized_sources(session, identity)
    await write_audit(session, identity, "mcp_list_sources", {"count": len(items)})
    return {"sources": items}