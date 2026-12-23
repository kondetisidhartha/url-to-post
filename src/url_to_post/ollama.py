"""Check the LLM's status, and start or stop a local Ollama server when asked."""

import asyncio
import os
import shutil
import signal
import subprocess
from urllib.parse import urlsplit

import httpx

from .config import Settings
from .errors import LLMUnavailableError
from .schemas import LLMStatus

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
START_TIMEOUT_SECONDS = 40
STOP_TIMEOUT_SECONDS = 10


def is_local_llm(settings: Settings) -> bool:
    return urlsplit(settings.llm_base_url).hostname in LOCAL_HOSTS


async def get_status(settings: Settings, can_control: bool) -> LLMStatus:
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
            update={"running": False, "model_ready": False, "can_start": can_control}
        )
    return status.model_copy(
        update={"model_ready": settings.llm_model in models, "can_stop": can_control}
    )


def find_ollama_pids(port: int) -> list[int]:
    """Find Ollama servers listening on a port. Any other program there is ignored."""
    try:
        listening = subprocess.run(
            ["lsof", "-nP", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        pids = [int(pid) for pid in listening.stdout.split()]
        return [pid for pid in pids if _is_ollama(pid)]
    except (OSError, subprocess.TimeoutExpired):
        return []


def _is_ollama(pid: int) -> bool:
    command = subprocess.run(
        ["ps", "-p", str(pid), "-o", "comm="], capture_output=True, text=True, timeout=5
    )
    return os.path.basename(command.stdout.strip()).lower() == "ollama"


class OllamaServer:
    """Starts and stops Ollama.

    When the app exits, only a process it started itself is stopped. The Stop button also stops
    one that was started elsewhere, because the user asked for it.
    """

    def __init__(self) -> None:
        self._process: subprocess.Popen | None = None
        self._lock = asyncio.Lock()

    async def start(self, settings: Settings) -> LLMStatus:
        async with self._lock:
            status = await get_status(settings, can_control=True)
            if status.running:
                return status
            if self._process is None or self._process.poll() is not None:
                self._process = self._launch(settings)
            async with asyncio.timeout(START_TIMEOUT_SECONDS):
                while self._process.poll() is None:
                    status = await get_status(settings, can_control=True)
                    if status.running:
                        return status
                    await asyncio.sleep(0.3)
            raise LLMUnavailableError("Ollama stopped right after starting. Run: ollama serve")

    async def stop_running(self, settings: Settings) -> LLMStatus:
        async with self._lock:
            await asyncio.to_thread(self.stop)
            port = urlsplit(settings.llm_base_url).port or 80
            for pid in await asyncio.to_thread(find_ollama_pids, port):
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass  # It stopped by itself in the meantime.
                except PermissionError as exc:
                    raise LLMUnavailableError("Ollama belongs to another user.") from exc
            async with asyncio.timeout(STOP_TIMEOUT_SECONDS):
                while (status := await get_status(settings, can_control=True)).running:
                    await asyncio.sleep(0.3)
            return status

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
