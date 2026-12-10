"""Application configuration."""

import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# In Docker Compose, always use service env vars (host `db`), not a local `.env` file.
_ENV_FILE = None if os.getenv("RUNNING_IN_DOCKER") == "1" else ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Secure Knowledge Assistant"
    environment: str = Field(default="development", alias="ENVIRONMENT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    database_url: str = Field(
        default="postgresql+asyncpg://ska:ska@localhost:5432/ska",
        alias="DATABASE_URL",
    )
    database_url_sync: str = Field(
        default="postgresql://ska:ska@localhost:5432/ska",
        alias="DATABASE_URL_SYNC",
    )

    api_key_pepper: str = Field(default="change-me-in-production", alias="API_KEY_PEPPER")

    embedding_model: str = Field(default="BAAI/bge-small-en-v1.5", alias="EMBEDDING_MODEL")
    embedding_dim: int = Field(default=384, alias="EMBEDDING_DIM")

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_base_url: str | None = Field(default=None, alias="OPENAI_BASE_URL")
    ollama_base_url: str = Field(default="http://localhost:11434/v1", alias="OLLAMA_BASE_URL")
    llm_model: str = Field(default="llama3.2:3b", alias="LLM_MODEL")
    ollama_model: str = Field(default="llama3.2:3b", alias="OLLAMA_MODEL")
    llm_provider: str = Field(default="ollama", alias="LLM_PROVIDER")

    docs_path: str = Field(default="sample_docs", alias="DOCS_PATH")
    handbook_subsection_chunking: bool = Field(default=True, alias="HANDBOOK_SUBSECTION_CHUNKING")

    rate_limit_per_minute: int = Field(default=120, alias="RATE_LIMIT_PER_MINUTE")

    mcp_bind_host: str = Field(default="0.0.0.0", alias="MCP_BIND_HOST")
    mcp_port: int = Field(default=8001, alias="MCP_PORT")


@lru_cache
def get_settings() -> Settings:
    return Settings()