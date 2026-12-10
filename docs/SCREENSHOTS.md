# Screenshots and diagram exports

Generated assets for architecture review, demos, and documentation.

## Regenerate

```bash
cd secure-knowledge-assistant
source .venv-demo/bin/activate

# Diagrams only (no Docker required):
python scripts/capture_visual_assets.py --diagrams-only

# Full capture (stack must be healthy):
docker compose up -d
curl -s http://localhost:8000/health   # {"status":"ok"}
python scripts/capture_visual_assets.py --base http://localhost:8000
```

First-time diagram rendering needs `scripts/vendor/mermaid.min.js` (see script header if missing).

## Layout

| Path | Description |
| --- | --- |
| `docs/screenshots/diagrams/*.png` | Exported Mermaid sources from `docs/diagrams/` |
| `docs/screenshots/app/ui-static.png` | Web UI layout (static HTML, no API) |
| `docs/screenshots/app/ui.png` | Live `/ui` |
| `docs/screenshots/app/ui-ask-response.png` | `/ui` after sample question |
| `docs/screenshots/app/swagger-docs.png` | Swagger UI `/docs` |
| `docs/screenshots/app/redoc.png` | ReDoc `/redoc` |
| `docs/screenshots/manifest.json` | Last run file list |

## Diagram sources

- `architecture.mmd` — system overview
- `ask-workflow.mmd` — LangGraph `/ask` nodes
- `ask-sequence.mmd` — request sequence
- `deployment.mmd` — Docker Compose ports
- `mcp-tools.mmd` — MCP trust boundary
- `retrieval.mmd` — hybrid FTS + pgvector fusion

### Vendor Mermaid (first time)

```bash
mkdir -p scripts/vendor && cd scripts/vendor
npm pack mermaid@10.9.3
tar -xzf mermaid-10.9.3.tgz && cp package/dist/mermaid.min.js .
```

Swagger, ReDoc, and live `/ui` answers require `curl -s http://localhost:8000/health` → `{"status":"ok"}`.