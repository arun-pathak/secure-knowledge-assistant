#!/usr/bin/env bash
# Pull the chat model into Ollama (Compose service or host CLI).
set -euo pipefail
MODEL="${OLLAMA_MODEL:-llama3.2:3b}"
cd "$(dirname "$0")/.."

if docker compose ps ollama 2>/dev/null | grep -q Up; then
  echo "Pulling via Docker Compose service ollama..."
  docker compose exec ollama ollama pull "${MODEL}"
elif command -v ollama >/dev/null 2>&1; then
  echo "Pulling via host ollama CLI..."
  ollama pull "${MODEL}"
else
  echo "No running 'ollama' container and no host 'ollama' binary."
  echo "Start one of:"
  echo "  docker compose --profile ollama up -d ollama"
  echo "  sudo apt install ollama   # or https://ollama.com/download"
  exit 1
fi

echo "Done. Set LLM_PROVIDER=ollama in .env and restart api."