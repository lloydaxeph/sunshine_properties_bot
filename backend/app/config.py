"""Central application configuration, loaded once from environment variables.

Every part of the app that needs a model name, API key, or tunable threshold
reads it from here rather than hardcoding it, so swapping models or tuning
retrieval behavior is a `.env` change, not a code change.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "data" / "knowledge_base"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # OpenAI
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_embedding_dimensions: int = 1536

    # Supabase / Postgres
    supabase_db_url: str = ""

    # Retrieval tuning
    retrieval_top_k: int = 5
    retrieval_similarity_threshold: float = 0.15

    # Conversation memory
    max_history_turns: int = 10
    max_prompt_tokens: int = 6000

    # CORS
    cors_allowed_origins: str = "http://localhost:5173"

    # Logging
    log_level: str = "INFO"

    # Knowledge base source directory (used by the indexing script)
    knowledge_base_dir: str = str(DEFAULT_KNOWLEDGE_BASE_DIR)

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
