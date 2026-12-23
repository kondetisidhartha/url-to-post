"""Check the LLM's status and start a local Ollama server when asked."""

import asyncio
import os
import shutil
import subprocess
from urllib.parse import urlsplit

import httpx

from .config import Settings
from .errors import LLMUnavailableError
from .schemas import LLMStatus

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
START_TIMEOUT_SECONDS = 40


def is_local_llm(settings: Settings) -> bool:
    return urlsplit(settings.llm_base_url).hostname in LOCAL_HOSTS


async def get_status(settings: Settings, can_start: bool) -> LLMStatus:
    status = LLMStatus(
        model=settings.llm_model, local=is_local_llm(settings), running=True, model_ready=True
    )
    if not status.local:
        return status  # Hosted providers are always on; a bad key is reported when generating.
    try:
        async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
            response = await client.get(f"{settings.llm_base_url.rstrip('/')}/models")
            response.raise_for_status()
            models = {model["id"] for model in response.json().get("data") or []}
    except (httpx.HTTPError, ValueError, KeyError):
        return status.model_copy(
            update={"running": False, "model_ready": False, "can_start": can_start}
        )
    return status.model_copy(update={"model_ready": settings.llm_model in models})


class OllamaServer:
    """Owns an Ollama process that this app started. One started elsewhere is never touched."""

    def __init__(self) -> None:
        self._process: subprocess.Popen | None = None
        self._lock = asyncio.Lock()

    async def start(self, settings: Settings) -> LLMStatus:
        async with self._lock:
            status = await get_status(settings, can_start=True)
            if status.running:
                return status
            if self._process is None or self._process.poll() is not None:
                self._process = self._launch(settings)
            async with asyncio.timeout(START_TIMEOUT_SECONDS):
                while self._process.poll() is None:
                    status = await get_status(settings, can_start=True)
                    if status.running:
                        return status
                    await asyncio.sleep(0.3)
            raise LLMUnavailableError("Ollama stopped right after starting. Run: ollama serve")

    @staticmethod
    def _launch(settings: Settings) -> subprocess.Popen:
        binary = shutil.which("ollama")
        if binary is None:
            raise LLMUnavailableError("Ollama is not installed. Get it from https://ollama.com")
        return subprocess.Popen(
            [binary, "serve"],
            env={**os.environ, "OLLAMA_HOST": urlsplit(settings.llm_base_url).netloc},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def stop(self) -> None:
        if self._process is None or self._process.poll() is not None:
            return
        self._process.terminate()
        try:
            self._process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._process.kill()
