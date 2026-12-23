"""The workflow itself. All four control flow patterns are ordinary Python.

The order is fixed in code: the model writes and judges, but never decides what runs next.
"""

import asyncio
from collections.abc import Awaitable

from ..core.errors import AppError
from .progress import Progress
from .schemas import Pattern
from .steps import Steps

MAX_DRAFTS = 3


async def run_workflow(steps: Steps, progress: Progress, outline: str) -> None:
    # SEQUENTIAL: the next steps need this draft, so wait for it.
    draft = await write(progress, "sequential", "Write draft 1", steps.write_draft(outline))

    # REPEAT: evaluate and improve, with a limit so it always ends.
    for number in range(1, MAX_DRAFTS + 1):
        async with progress.step("repeat", f"Evaluate draft {number}") as report:
            evaluation = await steps.evaluate(outline, draft)
            report(evaluation.feedback)

        # CONDITIONAL: the evaluation decides whether the loop goes on.
        async with progress.step("conditional", "Is the draft good enough?") as report:
            if not evaluation.needs_improvement:
                report("Yes. Leave the loop.")
                break
            if number == MAX_DRAFTS:
                report(f"No, but {MAX_DRAFTS} drafts is the limit. Use the last one.")
                break
            report("No. Write a better draft.")

        draft = await write(
            progress,
            "repeat",
            f"Write draft {number + 1}",
            steps.improve_draft(outline, draft, evaluation.feedback),
        )

    # PARALLEL: these two only need the finished draft, not each other.
    linkedin_post, picture = await asyncio.gather(
        optional(
            write(progress, "parallel", "Write LinkedIn post", steps.write_linkedin_post(draft))
        ),
        optional(write(progress, "parallel", "Describe picture", steps.describe_picture(draft))),
    )
    progress.send("result", article=draft, linkedin_post=linkedin_post, picture=picture)


async def write(progress: Progress, pattern: Pattern, title: str, work: Awaitable[str]) -> str:
    async with progress.step(pattern, title) as report:
        text = await work
        report(text)
        return text


async def optional(work: Awaitable[str]) -> str | None:
    """If one parallel step fails, keep the article and the other step's result."""
    try:
        return await work
    except AppError:
        return None
