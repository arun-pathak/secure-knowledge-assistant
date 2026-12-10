# Ollama setup (offline-friendly)

## Registry timeout (`registry.ollama.ai` / `i/o timeout`)

Docker often cannot reach the Ollama registry (DNS, firewall, or no internet). You can still run the app.

### Option A — No LLM (works now)

```bash
# default in docker-compose
LLM_PROVIDER=extractive
sudo docker compose up -d api
```

Answers use retrieval + extractive summaries (enough for many demo/auth tests).

### Option B — Ollama on the **host** (recommended when Docker network is blocked)

```bash
# Install on Ubuntu (uses your machine's network/DNS, not Docker's)
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2:3b
```

In `.env` or `docker compose` override for `api`:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434/v1
OLLAMA_MODEL=llama3.2:3b
```

```bash
sudo docker compose up -d --force-recreate api
```

### Option C — Ollama in Compose (when registry is reachable)

```bash
sudo docker compose --profile ollama up -d ollama
sudo ./scripts/pull_ollama_model.sh
```

Set:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434/v1
```

### Fix Docker DNS (optional)

Add to `/etc/docker/daemon.json`:

```json
{ "dns": ["8.8.8.8", "8.8.4.4"] }
```

Then `sudo systemctl restart docker` and retry the pull.

### Verify

```bash
curl http://localhost:11434/api/tags
# API uses Ollama only when a configured model appears in that list
```