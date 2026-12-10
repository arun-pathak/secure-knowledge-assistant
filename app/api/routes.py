"""REST API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from fastapi.responses import JSONResponse

from app.agent.graph import run_ask_workflow
from app.api.deps import require_identity
from app.api.ready import require_ready
from app.services.startup import status
from app.api.schemas import (
    AskRequest,
    AskResponse,
    Citation,
    HealthResponse,
    SearchResult,
    SourceItem,
)
from app.core.constants import ABSTENTION_MESSAGE, RESOURCE_UNAVAILABLE_MESSAGE
from app.retrieval.hybrid import hybrid_search
from app.retrieval.sources import get_authorized_section, list_authorized_sources
from app.services.audit import write_audit

router = APIRouter()


@router.get(
    "/health",
    tags=["health"],
    summary="Health and bootstrap status",
    response_model=HealthResponse,
    responses={
        503: {"description": "Starting or startup failed"},
    },
)
async def health():
    if status.error:
        return JSONResponse(
            {"status": "error", "detail": "startup failed — see container logs"},
            status_code=503,
        )
    if not status.ready:
        return JSONResponse({"status": "starting"}, status_code=503)
    return {"status": "ok"}


@router.post(
    "/ask",
    response_model=AskResponse,
    tags=["knowledge"],
    summary="Ask a question (grounded answer + citations)",
    responses={
        401: {"description": "Missing or invalid API key"},
        503: {"description": "Service still starting"},
    },
)
async def ask(
    body: AskRequest,
    _: None = Depends(require_ready),
    ctx: tuple = Depends(require_identity),
) -> AskResponse:
    session, identity = ctx
    try:
        result = await run_ask_workflow(session, identity, body.question)
        await write_audit(
            session,
            identity,
            "ask",
            {"question_length": len(body.question), "citation_count": len(result["citations"])},
        )
        return AskResponse(
            answer=result["answer"],
            citations=[Citation(**c) for c in result["citations"]],
        )
    except Exception:
        await session.rollback()
        raise


@router.get(
    "/sources",
    response_model=list[SourceItem],
    tags=["documents"],
    summary="List documents visible to the caller",
    responses={401: {"description": "Unauthorized"}},
)
async def sources(
    _: None = Depends(require_ready),
    ctx: tuple = Depends(require_identity),
) -> list[SourceItem]:
    session, identity = ctx
    items = await list_authorized_sources(session, identity)
    await write_audit(session, identity, "list_sources", {"count": len(items)})
    return [SourceItem(**i) for i in items]


@router.get(
    "/search",
    response_model=list[SearchResult],
    tags=["knowledge"],
    summary="Hybrid search over authorized chunks",
    responses={401: {"description": "Unauthorized"}},
)
async def search(
    q: str = Query(min_length=1, max_length=500, description="Search query"),
    _: None = Depends(require_ready),
    ctx: tuple = Depends(require_identity),
) -> list[SearchResult]:
    session, identity = ctx
    hits = await hybrid_search(session, identity, q, limit=10)
    await write_audit(session, identity, "search", {"query_length": len(q), "hits": len(hits)})
    out: list[SearchResult] = []
    for h in hits:
        excerpt = h.content[:400] + ("..." if len(h.content) > 400 else "")
        out.append(
            SearchResult(
                doc_id=h.doc_id,
                document_title=h.document_title,
                section_id=h.section_id,
                section_title=h.section_title,
                excerpt=excerpt,
                score=h.score,
            )
        )
    if not out:
        return []
    return out


@router.get(
    "/documents/{doc_id}/sections/{section_id}",
    tags=["documents"],
    summary="Get one authorized section by ID",
    responses={
        401: {"description": "Unauthorized"},
        404: {"description": "Not found or not authorized (indistinguishable)"},
    },
)
async def document_section(
    doc_id: str = Path(description="Document id, e.g. all-employee-handbook"),
    section_id: str = Path(description="Section slug from ingestion"),
    _: None = Depends(require_ready),
    ctx: tuple = Depends(require_identity),
) -> dict[str, str]:
    session, identity = ctx
    data = await get_authorized_section(session, identity, doc_id, section_id)
    await write_audit(
        session,
        identity,
        "get_document_section",
        {"doc_id": doc_id, "section_id": section_id, "found": data is not None},
    )
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=RESOURCE_UNAVAILABLE_MESSAGE,
        )
    return data