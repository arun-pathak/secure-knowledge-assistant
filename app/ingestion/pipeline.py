"""Ingest documents from disk into PostgreSQL."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text as sql_text

from app.core.config import get_settings
from app.db.models import Chunk, Document
from app.ingestion.embeddings import embed_texts
from app.ingestion.parser import load_markdown_file


async def ingest_directory(session: AsyncSession, directory: Path | None = None) -> int:
    settings = get_settings()
    root = directory or Path(settings.docs_path)
    if not root.is_absolute():
        root = Path.cwd() / root

    md_files = sorted(root.glob("*.md"))
    if not md_files:
        return 0

    # Replace all documents on full re-ingest (demo dataset is small).
    await session.execute(delete(Chunk))
    await session.execute(delete(Document))

    count = 0
    for path in md_files:
        doc_meta, sections = load_markdown_file(
            path, handbook_subsections=settings.handbook_subsection_chunking
        )
        document = Document(
            doc_id=doc_meta.doc_id,
            title=doc_meta.title,
            team=doc_meta.team,
            version=doc_meta.version,
            effective_date=doc_meta.effective_date,
            status=doc_meta.status,
            searchable=doc_meta.searchable,
            source_path=doc_meta.source_path,
        )
        session.add(document)
        await session.flush()

        texts = [s.content for s in sections]
        vectors = embed_texts(texts) if texts else []

        for section, vector in zip(sections, vectors, strict=True):
            chunk = Chunk(
                document_id=document.id,
                section_id=section.section_id,
                section_title=section.section_title,
                content=section.content,
                embedding=vector,
            )
            session.add(chunk)

        count += 1

    await session.commit()
    await session.execute(
        sql_text(
            "UPDATE chunks SET search_vector = to_tsvector('english', content)"
        )
    )
    await session.commit()
    return count