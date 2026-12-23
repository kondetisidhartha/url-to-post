"""Settings, read from environment variables or a local .env file."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Any OpenAI-compatible API works. The defaults point at a local Ollama server,
    # which ignores the key, but the client library requires a non-empty one.
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: SecretStr = SecretStr("ollama")
    llm_model: str = "llama3.2:3b"
    llm_timeout_seconds: float = 120
    llm_max_attempts: int = 3
    # Low, because posts should stick to the article rather than be inventive.
    llm_temperature: float = 0.3

    fetch_timeout_seconds: float = 15
    max_page_bytes: int = 3_000_000
    # Keeps the prompt inside a small local model's context window.
    max_article_chars: int = 8_000


@lru_cache
def get_settings() -> Settings:
    return Settings()
