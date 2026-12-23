"""Endpoint behind the Posts tab."""

from fastapi import APIRouter

from ..articles.reader import read_article
from ..core.config import SettingsDep
from ..core.llm import LLMClientDep
from .generator import generate_posts
from .schemas import PostRequest, PostResponse

router = APIRouter(prefix="/api/posts", tags=["Posts"])


@router.post("")
async def create_posts(
    body: PostRequest, settings: SettingsDep, client: LLMClientDep
) -> PostResponse:
    article = await read_article(str(body.url), settings)
    return await generate_posts(
        client,
        settings.llm_model,
        article,
        body.variants,
        max_attempts=settings.llm_max_attempts,
        temperature=settings.llm_temperature if settings.is_local_llm else None,
    )
