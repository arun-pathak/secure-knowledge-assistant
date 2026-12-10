"""MCP server (stdio or SSE) for Claude integration.

The caller's API key is read from the MCP host configuration environment variable
`MCP_API_KEY` (trusted side-channel, not from tool arguments or user prompts).
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from app.auth.api_keys import authenticate_api_key
from app.db.session import AsyncSessionLocal
from app.mcp.handlers import (
    get_document_section_handler,
    list_sources_handler,
    search_knowledge_handler,
)

mcp = FastMCP(
    "secure-knowledge-assistant",
    host=os.environ.get("MCP_BIND_HOST", "0.0.0.0"),
    port=int(os.environ.get("MCP_PORT", "8001")),
)


async def _with_identity():
    session = AsyncSessionLocal()
    raw = os.environ.get("MCP_API_KEY")
    identity = await authenticate_api_key(session, raw)
    if identity is None:
        await session.close()
        raise PermissionError("Unauthorized")
    return session, identity


@mcp.tool()
async def search_knowledge(query: str) -> dict:
    """Permission-filtered hybrid search over company knowledge."""
    session, identity = await _with_identity()
    try:
        return await search_knowledge_handler(session, identity, query)
    finally:
        await session.close()


@mcp.tool()
async def get_document_section(doc_id: str, section_id: str) -> dict:
    """Return one authorized section or a generic unavailable message."""
    session, identity = await _with_identity()
    try:
        return await get_document_section_handler(session, identity, doc_id, section_id)
    finally:
        await session.close()


@mcp.tool()
async def list_sources() -> dict:
    """List titles/doc_ids visible to the authenticated MCP caller."""
    session, identity = await _with_identity()
    try:
        return await list_sources_handler(session, identity)
    finally:
        await session.close()


if __name__ == "__main__":
    transport = os.environ.get("MCP_TRANSPORT", "sse")
    mcp.run(transport="stdio" if transport == "stdio" else "sse")