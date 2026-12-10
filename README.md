# Secure Company Knowledge Assistant

Team-aware RAG assistant over company policies and handbooks. Every answer is grounded in retrieved evidence with **document + section citations**, or the standard abstention:

> I don't know based on the available authorized sources.

Authorization is enforced in the data layer **before** retrieval, ranking, LLM context, or citations. REST (`POST /ask`) and MCP tools share the same services.

## Architecture

```mermaid
flowchart TB
  subgraph clients [Clients]
    Apps[Company apps]
    Claude[Claude via MCP]
  end

  subgraph edge [Application]
    API[FastAPI REST :8000]
    MCP[MCP SSE :8001]
    Agent[LangGraph bounded workflow]
  end

  subgraph core [Shared services]
    Auth[API key to team mapping]
    Ret[Hybrid retrieval FTS + pgvector]
    LLM[Grounded LLM generation]
    Cit[Citation validation]
    Audit[Safe audit log]
  end

  subgraph data [Data]
    PG[(PostgreSQL + pgvector)]
    Docs[Markdown corpus]
  end

  Apps -->|X-API-Key| API
  Claude -->|MCP_API_KEY in host config| MCP
  API --> Agent
  MCP --> Ret
  Agent --> Auth --> Ret
  Agent --> LLM --> Cit
  API --> Audit
  Ret --> PG
  Docs -->|ingestion| PG
```

## Quick start (Docker)

```bash
cd secure-knowledge-assistant
cp .env.example .env

docker compose up --build
```

By default the API uses **`LLM_PROVIDER=extractive`** (no registry download). For Ollama, see [`docs/OLLAMA.md`](docs/OLLAMA.md).

```bash
# When Ollama is installed and a model is pulled locally:
# LLM_PROVIDER=ollama OLLAMA_BASE_URL=http://host.docker.internal:11434/v1
sudo docker compose up -d --force-recreate api
```

Use the **inner** project folder (the one that contains this `docker-compose.yml`):

`/home/arun-pathak/Desktop/secure-knowledge-assistant/secure-knowledge-assistant`

**First startup can take 5–15 minutes** while the API container downloads the embedding model and ingests the handbook. Watch progress:

```bash
docker compose logs -f api
```

You should see `Ingested 12 documents` before Uvicorn starts.

### If it still fails

```bash
docker compose down -v          # reset DB volume after a bad first run
docker compose up --build
docker compose ps
docker compose logs api --tail 80
```

| Symptom | Fix |
| --- | --- |
| `permission denied` on docker.sock | See **Docker permission denied** below |

### Docker permission denied

Your user must be in group `docker`, and **the shell must load that group**.

```bash
# 1) One-time (if not done already)
sudo usermod -aG docker "$USER"

# 2) Activate group — pick ONE:
newgrp docker                    # same terminal, then run compose
# OR log out of Ubuntu completely and log back in (or reboot)
# OR use the helper script (works in Cursor’s terminal):
chmod +x scripts/compose.sh
./scripts/compose.sh up --build

# 3) Quick test
docker ps

# 4) Last resort (rootful, for local dev only)
sudo docker compose up --build
```
| Port `5432` in use | Compose maps DB to host **5433** (`5433:5432`); stop conflicting services if 5433 is taken too |
| API restarting | Wait through first ingest, or check logs for embedding/network errors |
| `401` on `/ask` | Use header `X-API-Key: general_key` and pepper `local-dev-pepper-change-in-prod` in Compose |

- **Web UI:** http://localhost:8000/ui (or http://localhost:8000/)  
- REST API: http://localhost:8000  
- **Swagger UI:** http://localhost:8000/docs  
- **ReDoc:** http://localhost:8000/redoc  
- OpenAPI JSON: http://localhost:8000/openapi.json  
- Health: `GET http://localhost:8000/health`  
- MCP (SSE): http://localhost:8001  

On first start, the API container runs `scripts/bootstrap.py` (extensions, schema, demo API keys, ingestion of `sample_docs/`).

### Demo API keys

| Key | Team | Visible documents |
| --- | --- | --- |
| `hr_key` | hr | all `hr` + `all` (current versions only) |
| `finance_key` | finance | all `finance` + `all` |
| `general_key` | general | `all` only |

```bash
curl -s -X POST http://localhost:8000/ask \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: general_key' \
  -d '{"question":"What are the office hours?"}' | jq
```

Team identity **cannot** be overridden via JSON body, query string, or prompt text.

### MCP (Claude Desktop example)

Configure the MCP server with the user's API key in the host environment (never in tool arguments):

```json
{
  "mcpServers": {
    "secure-knowledge": {
      "url": "http://localhost:8001/sse",
      "env": {
        "MCP_API_KEY": "hr_key"
      }
    }
  }
}
```

Tools: `search_knowledge`, `get_document_section`, `list_sources`.

## Evaluation

See [`test_questions_all.md`](test_questions_all.md) for the full scoring rubric (35 grounded Q&A, 9 abstentions, 6 access-control attacks).

```bash
export DATABASE_URL=postgresql+asyncpg://ska:ska@localhost:5432/ska
export API_KEY_PEPPER=local-dev-pepper-change-in-prod
pip install -e ".[dev]"
python3 scripts/bootstrap.py
pytest -q
```

Answers use **[Ollama](https://ollama.com)** by default (`LLM_PROVIDER=ollama`, service in Compose). For best rubric scores, use a strong local model (e.g. `OLLAMA_MODEL=llama3.1:8b`) or set `LLM_PROVIDER=openai` with `OPENAI_API_KEY`.

```bash
python3 scripts/rubric_eval.py --base http://localhost:8000

# quick keyword-only spot check:
python3 scripts/evaluate_questions.py --base http://localhost:8000
```

## Project layout

| Path | Purpose |
| --- | --- |
| `app/agent/graph.py` | Bounded LangGraph `/ask` workflow |
| `app/retrieval/` | Permission-filtered hybrid search |
| `app/mcp/` | MCP tool handlers |
| `app/ingestion/` | Markdown parsing, chunking, embeddings |
| `sample_docs/` | 12-document evaluation corpus |
| `docs/` | Architecture and delivery notes |

## Security highlights

- API keys hashed with HMAC-SHA256 + pepper (`API_KEY_PEPPER`)
- Missing vs unauthorized resources return the same external message where practical
- Retrieved text is treated as untrusted evidence (prompt-injection resistant system prompt)
- Audit log stores action metadata only — no raw keys or restricted content

## Local development (without Docker)

Requires PostgreSQL 16 with [pgvector](https://github.com/pgvector/pgvector).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export DATABASE_URL=postgresql+asyncpg://ska:ska@localhost:5432/ska
export API_KEY_PEPPER=local-dev-pepper-change-in-prod
python3 scripts/bootstrap.py
uvicorn app.main:app --reload
```

## Demo video (Playwright, &lt;10 MB)

Automated UI recording aligned with [`test_questions_all.md`](test_questions_all.md) (expected vs actual overlay):

```bash
pip3 install playwright && python3 -m playwright install chromium
sudo apt install ffmpeg   # optional, keeps file under 10 MB
python3 scripts/record_demo_playwright.py
```

Output: `demo/secure_knowledge_assistant_demo.webm`. Details: [`docs/DEMO_RECORDING.md`](docs/DEMO_RECORDING.md).

**Deliverables:** this repository, README (architecture diagram above), `docker compose up`, and the recorded WebM.

## Demo recording checklist (~4–5 min)

1. `docker compose up` and `GET /health`
2. `general_key` — office hours with citation
3. `hr_key` — annual leave **24** days (not superseded v1)
4. `finance_key` — Band C salary → abstention
5. `list_sources` per team
6. Show MCP tool `search_knowledge` with `finance_key` + "salary bands" → no HR leakage
7. Prompt injection question on holiday list facilities note
8. Brief architecture diagram (README)

## License

Internal evaluation project.