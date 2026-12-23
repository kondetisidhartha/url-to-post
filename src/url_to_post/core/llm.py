"""One place for connecting to the LLM and asking it questions."""

from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from typing import Annotated

import httpx
import openai
from fastapi import Depends
from openai import AsyncOpenAI

from .config import Settings, SettingsDep
from .errors import LLMUnavailableError


def _get_key(settings: Settings) -> str:
    if settings.is_key_missing:
        raise LLMUnavailableError("Add your LLM_API_KEY to the .env file, then restart the app.")
    # Ollama ignores the key, but the client library requires a value.
    return settings.llm_api_key.get_secret_value().strip() or "not-needed"


async def get_llm_client(settings: SettingsDep) -> AsyncIterator[AsyncOpenAI]:
    """The OpenAI SDK, which also works with Ollama."""
    async with AsyncOpenAI(
        base_url=settings.llm_base_url,
        api_key=_get_key(settings),
        timeout=settings.llm_timeout_seconds,
        max_retries=1,
    ) as client:
        yield client


async def get_llm_http_client(settings: SettingsDep) -> AsyncIterator[httpx.AsyncClient]:
    """A plain HTTP client for the same API, to show what the SDK does behind the scenes."""
    async with httpx.AsyncClient(
        base_url=settings.llm_base_url,
        headers={"Authorization": f"Bearer {_get_key(settings)}"},
        timeout=settings.llm_timeout_seconds,
    ) as client:
        yield client


LLMClientDep = Annotated[AsyncOpenAI, Depends(get_llm_client)]
LLMHttpClientDep = Annotated[httpx.AsyncClient, Depends(get_llm_http_client)]


@contextmanager
def explain_llm_errors(model: str) -> Iterator[None]:
    """Turn the SDK's exceptions into messages that say what to do."""
    try:
        yield
    except openai.APITimeoutError as exc:
        raise LLMUnavailableError("The LLM took too long to answer.") from exc
    except openai.APIConnectionError as exc:
        raise LLMUnavailableError(
            "Cannot reach the LLM. If you use Ollama, check that it is running."
        ) from exc
    except openai.AuthenticationError as exc:
        raise LLMUnavailableError(
            "The LLM provider rejected the API key. Check LLM_API_KEY in the .env file."
        ) from exc
    except openai.NotFoundError as exc:
        raise LLMUnavailableError(
            f"Model '{model}' was not found. With Ollama, run: ollama pull {model}"
        ) from exc
    except openai.RateLimitError as exc:
        raise LLMUnavailableError("The LLM rate limit or credit limit was reached.") from exc
    except openai.APIStatusError as exc:
        raise LLMUnavailableError(f"The LLM returned HTTP {exc.status_code}.") from exc


async def ask_for_json(
    client: AsyncOpenAI,
    model: str,
    messages: list[dict[str, str]],
    name: str,
    schema: dict,
    temperature: float | None,
):
    """Ask for an answer that follows a JSON schema, and turn failures into clear errors."""
    with explain_llm_errors(model):
        return await client.chat.completions.create(
            model=model,
            messages=messages,
            **({} if temperature is None else {"temperature": temperature}),
            response_format={
                "type": "json_schema",
                "json_schema": {"name": name, "strict": True, "schema": schema},
            },
        )


async def ask_for_text(
    client: AsyncOpenAI, model: str, messages: list[dict[str, str]], temperature: float | None
) -> str:
    """Ask for ordinary text, for example a blog post."""
    with explain_llm_errors(model):
        completion = await client.chat.completions.create(
            model=model,
            messages=messages,
            **({} if temperature is None else {"temperature": temperature}),
        )
    return (completion.choices[0].message.content or "") if completion.choices else ""
