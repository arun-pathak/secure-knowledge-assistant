FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTEMBED_CACHE_PATH=/app/.cache

COPY pyproject.toml README.md ./
COPY app ./app
COPY scripts ./scripts
COPY sample_docs ./sample_docs

RUN pip install --upgrade pip && pip install .

RUN mkdir -p /app/.cache \
    && useradd -m -u 10001 appuser \
    && chown -R appuser:appuser /app \
    && chmod +x /app/scripts/entrypoint.sh

USER appuser

EXPOSE 8000 8001

ENTRYPOINT ["sh", "/app/scripts/entrypoint.sh"]