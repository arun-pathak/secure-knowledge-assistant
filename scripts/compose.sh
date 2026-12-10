#!/usr/bin/env bash
# Run docker compose even when the current shell has not picked up the docker group yet.
set -euo pipefail
cd "$(dirname "$0")/.."

run() {
  docker compose "$@"
}

if docker info >/dev/null 2>&1; then
  run "$@"
  exit 0
fi

if getent group docker | grep -qE '\b'"$USER"'\b'; then
  echo "Docker daemon reachable but socket denied — activating group 'docker' for this command..."
  exec sg docker -c "cd $(pwd) && docker compose $(printf '%q ' "$@")"
fi

echo "User $USER is not in the docker group." >&2
echo "Run once: sudo usermod -aG docker $USER" >&2
echo "Then log out and back in (or reboot), or run: newgrp docker" >&2
exit 1