"""Step 2: the image model draws the approved description. This is the step that costs money."""

import base64
import binascii
from collections.abc import AsyncIterator
from typing import Annotated

import openai
from fastapi import Depends
from openai import AsyncOpenAI

from ..core.config import SettingsDep
from ..core.errors import ImageUnavailableError, KeyMissingError

NO_TEXT = "Do not include any text, letters, numbers or logos."
# The first bytes of a file show its real type.
SIGNATURES = {b"\x89PNG": "image/png", b"\xff\xd8\xff": "image/jpeg", b"RIFF": "image/webp"}


async def get_image_client(settings: SettingsDep) -> AsyncIterator[AsyncOpenAI]:
    if settings.is_image_key_missing:
        raise KeyMissingError(
            "Creating images needs an API key. Add IMAGE_API_KEY to the .env file, "
            "then restart the app."
        )
    async with AsyncOpenAI(
        base_url=settings.image_base_url,
        api_key=settings.image_api_key.get_secret_value().strip(),
        timeout=settings.image_timeout_seconds,
        # Never retry on its own, because each request could be charged.
        max_retries=0,
    ) as client:
        yield client


ImageClientDep = Annotated[AsyncOpenAI, Depends(get_image_client)]


async def generate_image(
    client: AsyncOpenAI, description: str, *, model: str, size: str, quality: str
) -> tuple[bytes, str]:
    """Return the picture and its media type, such as image/png."""
    try:
        response = await client.images.generate(
            model=model,
            prompt=f"{description}\n\n{NO_TEXT}",
            size=size,
            quality=quality,
            n=1,
        )
    except openai.APITimeoutError as exc:
        raise ImageUnavailableError(
            "The image took too long. It may still be charged, so check your usage before retrying."
        ) from exc
    except openai.APIConnectionError as exc:
        raise ImageUnavailableError("Cannot reach the image service.") from exc
    except openai.APIStatusError as exc:
        raise ImageUnavailableError(explain(exc.status_code)) from exc

    try:
        image = base64.b64decode(response.data[0].b64_json, validate=True)
    except (TypeError, IndexError, binascii.Error) as exc:
        raise ImageUnavailableError("The image service sent no image.") from exc
    for signature, media_type in SIGNATURES.items():
        if image.startswith(signature):
            return image, media_type
    raise ImageUnavailableError("The image service sent an unknown file type.")


def explain(status: int) -> str:
    return {
        400: "The image service refused this description. Change it and try again.",
        401: "The image service rejected the API key. Check IMAGE_API_KEY in the .env file.",
        403: "This API key may not create images. OpenAI may ask you to verify your account first.",
        404: "The image model was not found. Check IMAGE_MODEL in the .env file.",
        429: "The image service's rate limit or credit limit was reached.",
    }.get(status, f"The image service returned HTTP {status}.")
