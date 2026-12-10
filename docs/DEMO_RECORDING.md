# Playwright demo video (<10 MB)

Records the **Web UI** (`/ui`) against cases from [`test_questions_all.md`](../test_questions_all.md). An on-screen overlay shows **expected vs actual** answer and citation for grading transparency.

## Deliverables checklist

| Item | Location |
| --- | --- |
| Code repository | This repo |
| README + **Mermaid graph** | [`README.md`](../README.md#architecture) |
| Docker Compose | `docker compose up` |
| Demo video (<10 MB) | `demo/secure_knowledge_assistant_demo.webm` (after you run the script) |

## Prerequisites

1. Stack healthy:

   ```bash
   curl -s http://localhost:8000/health
   # {"status":"ok"}
   ```

2. Python + Playwright (use a **venv** on Ubuntu 24.04):

   ```bash
   chmod +x scripts/setup_demo_venv.sh
   ./scripts/setup_demo_venv.sh
   source .venv-demo/bin/activate
   ```

   Inside the venv, `python` is available. Do **not** use `sudo apt install node-playwright`.

3. **ffmpeg** (recommended) for compression under 10 MB:

   ```bash
   sudo apt install ffmpeg
   ```

## Record

```bash
cd secure-knowledge-assistant
source .venv-demo/bin/activate
python scripts/record_demo_playwright.py
```

Options:

```bash
python3 scripts/record_demo_playwright.py \
  --base http://localhost:8000 \
  --out demo/secure_knowledge_assistant_demo.webm \
  --max-mb 10 \
  --pause 3.5
```

Output default: `demo/secure_knowledge_assistant_demo.webm`

## What the video covers

Script `scripts/demo_test_cases.py` mirrors rubric sections **A, B, C, D** (10 representative questions + sources tab). Full matrix remains in `test_questions_all.md`.

## Troubleshooting

| Issue | Action |
| --- | --- |
| API not ready | `docker compose logs -f api` until ingest completes |
| Video >10 MB | Install `ffmpeg`, reduce `--pause`, or lower resolution in script |
| Wrong answers | Set `LLM_PROVIDER=ollama` with a pulled model, or tune extractive mode |