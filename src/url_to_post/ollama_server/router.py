"""Endpoints behind the status bar and the Start/Stop Ollama button."""

from fastapi import APIRouter, Request

from ..core.config import Settings, SettingsDep
from ..core.errors import LLMUnavailableError, NotAllowedError
from ..core.security import is_this_computer
from .schemas import LLMStatus
from .server import OllamaServer, get_status

router = APIRouter(prefix="/api/llm", tags=["LLM status"])
ollama = OllamaServer()


def may_control_ollama(request: Request, settings: Settings) -> bool:
    return is_this_computer(request) and settings.is_local_llm


@router.get("")
async def llm_status(request: Request, settings: SettingsDep) -> LLMStatus:
    return await get_status(settings, can_control=may_control_ollama(request, settings))


@router.post("/start")
async def start_llm(request: Request, settings: SettingsDep) -> LLMStatus:
    if not may_control_ollama(request, settings):
        raise NotAllowedError("Ollama can only be controlled from the computer it runs on.")
    try:
        return await ollama.start(settings)
    except TimeoutError as exc:
        raise LLMUnavailableError("Ollama did not start in time. Run: ollama serve") from exc


@router.post("/stop")
async def stop_llm(request: Request, settings: SettingsDep) -> LLMStatus:
    if not may_control_ollama(request, settings):
        raise NotAllowedError("Ollama can only be controlled from the computer it runs on.")
    try:
        return await ollama.stop_running(settings)
    except TimeoutError as exc:
        raise LLMUnavailableError(
            "Ollama is still running. Stop it in the app or terminal where it was started."
        ) from exc
