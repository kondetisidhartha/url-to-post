"""Endpoints behind the Images tab. Describing and creating are separate, so a person decides."""

from fastapi import APIRouter, Depends, Response

from ..articles.reader import read_article
from ..core.config import Settings, SettingsDep
from ..core.llm import LLMClientDep
from ..core.security import require_this_computer
from .describer import describe_image
from .generator import ImageClientDep, generate_image
from .schemas import DescriptionRequest, DescriptionResponse, ImageRequest, ImageStatus

router = APIRouter(prefix="/api/images", tags=["Images"])


@router.get("")
async def image_status(settings: SettingsDep) -> ImageStatus:
    return ImageStatus(
        key_missing=settings.is_image_key_missing,
        model=settings.image_model,
        price=describe_price(settings),
    )


@router.post("/description")
async def create_description(
    body: DescriptionRequest, settings: SettingsDep, client: LLMClientDep
) -> DescriptionResponse:
    article = await read_article(str(body.url), settings)
    return await describe_image(
        client,
        settings.llm_model,
        article,
        max_attempts=settings.llm_max_attempts,
        temperature=settings.llm_temperature if settings.is_local_llm else None,
    )


# Only this computer's own page may spend money with the key.
@router.post("", dependencies=[Depends(require_this_computer)], response_class=Response)
async def create_image(
    body: ImageRequest, settings: SettingsDep, client: ImageClientDep
) -> Response:
    image, media_type = await generate_image(
        client,
        body.description,
        model=settings.image_model,
        size=settings.image_size,
        quality=settings.image_quality,
    )
    return Response(image, media_type=media_type, headers={"Cache-Control": "no-store"})


def describe_price(settings: Settings) -> str:
    """OpenAI's listed price in December 2026. Other settings have other prices."""
    defaults = Settings.model_fields
    names = ("image_base_url", "image_model", "image_size", "image_quality")
    if all(getattr(settings, name) == defaults[name].default for name in names):
        return "about $0.005 per image"
    return "see your provider's prices"
