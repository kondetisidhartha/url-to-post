"""Report each step while the workflow is still running."""

import asyncio
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from itertools import count

from ..core.errors import AppError
from .schemas import Event, Pattern


class Progress:
    """Collects events from the workflow, so the web response can send them one by one."""

    def __init__(self) -> None:
        self._events: asyncio.Queue[Event | None] = asyncio.Queue()
        self._numbers = count(1)
        self._start = time.monotonic()

    def send(self, type: str, **details) -> None:
        at = round(time.monotonic() - self._start, 1)
        self._events.put_nowait(Event(type=type, at=at, **details))

    @asynccontextmanager
    async def step(self, pattern: Pattern, title: str) -> AsyncIterator[Callable[[str], None]]:
        """Report when a step starts and ends. The step passes its result to the given function."""
        number, texts = next(self._numbers), []
        self.send("started", step=number, pattern=pattern, title=title)
        try:
            yield texts.append
        except AppError as exc:
            self.send("failed", step=number, text=str(exc))
            raise
        self.send("finished", step=number, text="\n".join(texts))

    async def follow(self, work: Awaitable[None]) -> AsyncIterator[Event]:
        """Run the work and yield its events. Stops the work when nobody is listening anymore."""
        task = asyncio.ensure_future(self._run(work))
        try:
            while (event := await self._events.get()) is not None:
                yield event
        finally:
            task.cancel()

    async def _run(self, work: Awaitable[None]) -> None:
        try:
            await work
        except AppError as exc:
            self.send("failed", text=str(exc))
        except Exception:
            self.send("failed", text="Something went wrong.")
            raise
        finally:
            self._events.put_nowait(None)
