"""One place for connecting to the LLM and asking it questions."""

from collections.abc import AsyncIterator
from typing import Annotated

import openai
from fastapi import Depends
from openai import AsyncOpenAI

from .config import SettingsDep
from .errors import LLMUnavailableError


async def get_llm_client(settings: SettingsDep) -> AsyncIterator[AsyncOpenAI]:
    if settings.is_key_missing:
        raise LLMUnavailableError("Add your LLM_API_KEY to the .env file, then restart the app.")
    async with AsyncOpenAI(
        base_url=settings.llm_base_url,
        # The library requires a value, even though Ollama ignores it.
        api_key=settings.llm_api_key.get_secret_value().strip() or "not-needed",
        timeout=settings.llm_timeout_seconds,
        max_retries=1,
    ) as client:
        yield client


LLMClientDep = Annotated[AsyncOpenAI, Depends(get_llm_client)]


async def ask_for_json(
    client: AsyncOpenAI,
    model: str,
    messages: list[dict[str, str]],
    name: str,
    schema: dict,
    temperature: float | None,
):
    """Ask for an answer that follows a JSON schema, and turn failures into clear errors."""
    try:
        return await client.chat.completions.create(
            model=model,
            messages=messages,
            **({} if temperature is None else {"temperature": temperature}),
            response_format={
                "type": "json_schema",
                "json_schema": {"name": name, "strict": True, "schema": schema},
            },
        )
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
