#!/usr/bin/env bash
# Playwright demo deps (Ubuntu 24.04 — use a venv, not system pip).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv-demo
# shellcheck source=/dev/null
source .venv-demo/bin/activate
pip install --upgrade pip
pip install playwright
python -m playwright install chromium
echo ""
echo "Ready. Record with:"
echo "  source .venv-demo/bin/activate"
echo "  python scripts/record_demo_playwright.py"