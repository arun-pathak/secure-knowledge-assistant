"""Permission-filtered hybrid retrieval (FTS + vector)."""

from __future__ import annotations

import asyncio

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identity import CallerIdentity
from app.core.constants import RRF_K
from app.ingestion.embeddings import embed_texts
from app.retrieval.schemas import EvidenceChunk


def _team_filter(identity: CallerIdentity):
    allowed = identity.allowed_teams()
    from app.db.models import Document

    return Document.team.in_(allowed)


async def hybrid_search(
    session: AsyncSession,
    identity: CallerIdentity,
    query: str,
    *,
    limit: int = 8,
) -> list[EvidenceChunk]:
    from app.db.models import Chunk, Document

    allowed = _team_filter(identity)
    q = query.strip()
    if not q:
        return []

    try:
        query_vec = (await asyncio.to_thread(embed_texts, [q]))[0]
    except Exception:
        query_vec = None
    vec_literal = None
    if query_vec is not None:
        vec_literal = "[" + ",".join(str(x) for x in query_vec) + "]"

    # Full-text rank
    fts_stmt = (
        select(
            Chunk.id.label("chunk_id"),
            Document.doc_id,
            Document.title,
            Chunk.section_id,
            Chunk.section_title,
            Chunk.content,
            Document.version,
            Document.effective_date,
            Document.team,
            func.ts_rank(Chunk.search_vector, func.plainto_tsquery("english", q)).label("fts_rank"),
        )
        .join(Document, Chunk.document_id == Document.id)
        .where(Document.searchable.is_(True), allowed)
        .where(Chunk.search_vector.op("@@")(func.plainto_tsquery("english", q)))
        .order_by(text("fts_rank DESC"))
        .limit(limit * 2)
    )

    fts_result = await session.execute(fts_stmt)
    vec_result = None
    if vec_literal is not None:
        teams = list(identity.allowed_teams())
        team_in = ", ".join(f"'{t.replace(chr(39), chr(39) + chr(39))}'" for t in teams)
        vec_stmt = text(
            f"""
            SELECT c.id AS chunk_id, d.doc_id, d.title, c.section_id, c.section_title,
                   c.content, d.version, d.effective_date, d.team,
                   1 - (c.embedding <=> CAST(:qv AS vector)) AS vec_score
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.searchable = TRUE
              AND c.embedding IS NOT NULL
              AND d.team IN ({team_in})
            ORDER BY c.embedding <=> CAST(:qv AS vector)
            LIMIT :lim
            """
        )
        try:
            vec_result = await session.execute(vec_stmt, {"qv": vec_literal, "lim": limit * 2})
        except Exception:
            vec_result = None

    fused: dict[str, dict] = {}

    def add_row(row, source: str, rank: int) -> None:
        cid = str(row.chunk_id)
        rrf = 1.0 / (RRF_K + rank)
        if cid not in fused:
            fused[cid] = {
                "row": row,
                "score": 0.0,
            }
        fused[cid]["score"] += rrf

    for i, row in enumerate(fts_result.all()):
        add_row(row, "fts", i + 1)
    if vec_result is not None:
        for i, row in enumerate(vec_result.all()):
            add_row(row, "vec", i + 1)

    ordered = sorted(fused.values(), key=lambda x: x["score"], reverse=True)[:limit]
    out: list[EvidenceChunk] = []
    for item in ordered:
        row = item["row"]
        out.append(
            EvidenceChunk(
                chunk_id=str(row.chunk_id),
                doc_id=str(row.doc_id),
                document_title=str(row.title),
                section_id=str(row.section_id),
                section_title=str(row.section_title),
                content=str(row.content),
                version=str(row.version),
                effective_date=row.effective_date,
                team=str(row.team),
                score=float(item["score"]),
            )
        )
    return out