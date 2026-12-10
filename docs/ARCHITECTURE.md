# Architecture

See the [README diagram](../README.md#architecture) for the system graph. PNG exports: [`SCREENSHOTS.md`](SCREENSHOTS.md).

## Trust boundaries

1. **Clients** hold API keys; they must not send team/role in the request body.
2. **Application** maps keys to `CallerIdentity.team` and passes that identity into every query.
3. **PostgreSQL** stores documents, chunks, embeddings, and hashed keys. The database is not exposed publicly in Compose.

## Retrieval

Hybrid reciprocal-rank fusion of:

- PostgreSQL `tsvector` full-text search
- pgvector cosine distance (`fastembed` local embeddings)

Filters applied before ranking:

- `documents.searchable = true` (excludes superseded leave policy v1)
- `documents.team IN ('all', caller.team)`

## Agent bounds

LangGraph workflow limits:

- 2 retrieval attempts, 1 query rewrite
- Evidence sufficiency threshold before LLM call
- Citation validation against retrieved chunks only

## MCP identity

`MCP_API_KEY` is set in the MCP **host** configuration (Claude Desktop, IDE, or orchestrator), analogous to `X-API-Key` on REST. Tool parameters never accept team or key material.