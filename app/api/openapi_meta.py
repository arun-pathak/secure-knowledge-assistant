"""OpenAPI / Swagger metadata."""

OPENAPI_DESCRIPTION = """
Team-aware company knowledge API. Answers are grounded in authorized documents with citations,
or a standard abstention when evidence is insufficient.

## Authentication

Send a demo or production API key on every request (except `/health` and this UI):

- Header: **`X-API-Key: general_key`** (recommended)
- Alternative: **`Authorization: Bearer <key>`**

Team identity is derived **only** from the key. Do not send team or role in the JSON body.

| Key | Team | Access |
| --- | --- | --- |
| `general_key` | general | `all` documents |
| `hr_key` | hr | `hr` + `all` |
| `finance_key` | finance | `finance` + `all` |

## Web UI

Interactive chat-style UI: [**/ui**](/ui)
"""

OPENAPI_TAGS = [
    {"name": "health", "description": "Liveness and bootstrap status."},
    {"name": "knowledge", "description": "Ask questions and search authorized content."},
    {"name": "documents", "description": "List and fetch authorized sources."},
]