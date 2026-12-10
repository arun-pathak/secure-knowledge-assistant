"""FastAPI dependencies."""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.api_keys import authenticate_api_key
from app.auth.identity import CallerIdentity
from app.core.constants import API_KEY_HEADER
from app.db.session import get_db_session


async def require_identity(
    session: AsyncSession = Depends(get_db_session),
    x_api_key: str | None = Header(default=None, alias=API_KEY_HEADER),
    authorization: str | None = Header(default=None),
) -> tuple[AsyncSession, CallerIdentity]:
    raw: str | None = x_api_key
    if not raw and authorization and authorization.lower().startswith("bearer "):
        raw = authorization[7:].strip()
    identity = await authenticate_api_key(session, raw)
    if identity is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return session, identity