"""Settings, read from environment variables or a local .env file."""

from functools import lru_cache
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Any OpenAI-compatible API works. The defaults point at a local Ollama server,
    # which needs no key.
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = "llama3.2:3b"
    llm_timeout_seconds: float = 120
    llm_max_attempts: int = 3
    # Low, because posts should stick to the article rather than be inventive.
    # Only sent to a local LLM, because some hosted models reject the setting.
    llm_temperature: float = 0.3

    fetch_timeout_seconds: float = 15
    max_page_bytes: int = 3_000_000
    # Keeps the prompt inside a small local model's context window.
    max_article_chars: int = 8_000

    max_pdf_bytes: int = 5_000_000
    # A longer invoice is refused, because cutting it off could lose the total.
    max_invoice_chars: int = 8_000
    invoice_db_path: str = "invoices.db"

    # Images need a hosted model and a separate key, so nothing is charged by surprise.
    image_base_url: str = "https://api.openai.com/v1"
    image_api_key: SecretStr = SecretStr("")
    image_model: str = "gpt-image-2.5-sunburst"
    image_size: str = "1536x1024"
    image_quality: str = "low"
    image_timeout_seconds: float = 180

    @property
    def is_local_llm(self) -> bool:
        return urlsplit(self.llm_base_url).hostname in LOCAL_HOSTS

    @property
    def is_key_missing(self) -> bool:
        """A hosted LLM needs a real key, not the placeholder from .env.example."""
        return not self.is_local_llm and _is_placeholder(self.llm_api_key)

    @property
    def is_image_key_missing(self) -> bool:
        return _is_placeholder(self.image_api_key)


def _is_placeholder(key: SecretStr) -> bool:
    return key.get_secret_value().strip() in ("", "your-key-here")


@lru_cache
def get_settings() -> Settings:
    return Settings()


SettingsDep = Annotated[Settings, Depends(get_settings)]
