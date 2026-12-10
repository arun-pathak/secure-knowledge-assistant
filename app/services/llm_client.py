"""Chat completion client (Ollama OpenAI-compatible API and OpenAI)."""

from __future__ import annotations

import json
import re
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.core.constants import HTTP_CONNECT_TIMEOUT, LLM_TIMEOUT


def _ollama_root_url() -> str:
    settings = get_settings()
    base = (settings.ollama_base_url or "http://localhost:11434/v1").rstrip("/")
    if base.endswith("/v1"):
        return base[:-3]
    parsed = urlparse(base)
    return f"{parsed.scheme}://{parsed.netloc}"


async def ollama_model_available() -> bool:
    """True if Ollama is reachable and the configured model is present locally."""
    settings = get_settings()
    model = settings.ollama_model or settings.llm_model
    root = _ollama_root_url()
    timeout = httpx.Timeout(5.0, connect=HTTP_CONNECT_TIMEOUT)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(f"{root}/api/tags")
            resp.raise_for_status()
            data = resp.json()
    except Exception:
        return False
    names = {m.get("name", "").split(":")[0] for m in data.get("models", [])}
    full = {m.get("name", "") for m in data.get("models", [])}
    target_base = model.split(":")[0]
    if model in full:
        return True
    return any(n == target_base or n.startswith(f"{target_base}:") for n in full)


def parse_json_object(text: str) -> dict:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group())
        raise


async def chat_completion_json(
    *,
    system: str,
    user: str,
) -> dict:
    settings = get_settings()
    provider = (settings.llm_provider or "ollama").lower()

    if provider == "openai":
        api_key = (settings.openai_api_key or "").strip()
        if not api_key:
            raise ValueError("OPENAI_API_KEY not configured")
        base = (settings.openai_base_url or "https://api.openai.com/v1").rstrip("/")
        model = settings.llm_model
        headers = {"Authorization": f"Bearer {api_key}"}
        use_json_mode = True
    else:
        base = (settings.ollama_base_url or "http://localhost:11434/v1").rstrip("/")
        model = settings.ollama_model or settings.llm_model
        headers = {}
        use_json_mode = False

    url = f"{base}/chat/completions"
    payload: dict = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if use_json_mode:
        payload["response_format"] = {"type": "json_object"}

    total = 180.0 if provider != "openai" else LLM_TIMEOUT
    timeout = httpx.Timeout(total, connect=HTTP_CONNECT_TIMEOUT)
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    content = data["choices"][0]["message"]["content"]
    return parse_json_object(content)