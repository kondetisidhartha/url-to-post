"""Endpoint behind the Control flow tab."""

from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..core.config import SettingsDep
from ..core.llm import LLMClientDep
from .flow import run_workflow
from .progress import Progress
from .schemas import WorkflowRequest
from .steps import Steps

router = APIRouter(prefix="/api/workflow", tags=["Control flow"])


@router.post("")
async def start_workflow(
    body: WorkflowRequest, settings: SettingsDep, client: LLMClientDep
) -> StreamingResponse:
    """Send one JSON object per line while the workflow runs."""
    temperature = settings.llm_temperature if settings.is_local_llm else None
    steps = Steps(client, settings.llm_model, temperature)
    progress = Progress()

    async def lines() -> AsyncIterator[str]:
        async for event in progress.follow(run_workflow(steps, progress, body.outline)):
            yield event.model_dump_json(exclude_none=True) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")
