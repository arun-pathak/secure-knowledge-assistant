"""Pytest fixtures (PostgreSQL + ingestion required)."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.auth.api_keys import ensure_demo_keys
from app.core.config import get_settings
from app.db.base import Base
from app.ingestion.pipeline import ingest_directory
from app.main import create_app
from scripts.bootstrap import main as bootstrap_main


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set — start docker compose db or export DATABASE_URL")
    return url


@pytest_asyncio.fixture(scope="session")
async def prepared_db(database_url: str):
    os.environ["DATABASE_URL"] = database_url
    get_settings.cache_clear()
    await bootstrap_main()
    yield
    engine = create_async_engine(database_url)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(prepared_db, database_url: str) -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(database_url)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def client(prepared_db) -> AsyncGenerator[AsyncClient, None]:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac