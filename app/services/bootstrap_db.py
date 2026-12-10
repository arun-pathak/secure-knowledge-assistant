"""Initialize database, API keys, and document ingestion."""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.auth.api_keys import ensure_demo_keys
from app.core.config import get_settings
from app.db import models
from app.db.base import Base
from app.ingestion.pipeline import ingest_directory

PROJECT_ROOT = Path(__file__).resolve().parents[2]


async def bootstrap_database() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS ix_chunks_search_vector
                ON chunks USING gin (search_vector)
                """
            )
        )

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        await ensure_demo_keys(session)
        existing = await session.scalar(select(func.count()).select_from(models.Document))
        force = os.environ.get("FORCE_REINGEST", "").lower() in {"1", "true", "yes"}
        if not existing or force:
            docs_path = Path(settings.docs_path)
            if not docs_path.is_absolute():
                docs_path = PROJECT_ROOT / docs_path
            print(
                "Ingesting documents (first run downloads embedding model; may take several minutes)..."
            )
            count = await ingest_directory(session, docs_path)
            print(f"Ingested {count} documents from {docs_path}")
        else:
            print(f"Skipping ingestion ({existing} documents already loaded).")

        chunk_count = await session.scalar(select(func.count()).select_from(models.Chunk))
        if chunk_count:
            await session.execute(
                text(
                    """
                    CREATE INDEX IF NOT EXISTS ix_chunks_embedding
                    ON chunks USING hnsw (embedding vector_cosine_ops)
                    """
                )
            )
            await session.commit()

    await engine.dispose()