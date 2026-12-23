"""The single steps. Each one is a small function that knows nothing about the others."""

import re
from dataclasses import dataclass

from openai import AsyncOpenAI
from pydantic import ValidationError

from ..articles.extractor import Article
from ..core.errors import GenerationError
from ..core.llm import ask_for_json, ask_for_text
from ..images.describer import describe_image
from .schemas import Coverage, Evaluation

MIN_WORDS = 120
MAX_WORDS = 350

WRITER = """\
You write short, clear blog posts for technical and non-technical readers.
Use plain words and no marketing language. Write 150 to 250 words in Markdown, with a title and
short paragraphs. Cover every point of the outline, and do not invent facts, names or numbers.
Return only the blog post.
"""
EVALUATOR = """\
You check blog post drafts. Answer whether the draft says the given point, in any words.
"""
LINKEDIN_WRITER = """\
You write LinkedIn posts about blog posts. Write 40 to 100 words in plain text, without Markdown.
Start with the most useful point. Only use what the blog post says, and add at most two hashtags.
Return only the LinkedIn post.
"""


@dataclass(frozen=True)
class Steps:
    client: AsyncOpenAI
    model: str
    temperature: float | None

    async def write_draft(self, outline: str) -> str:
        return await self._write(
            WRITER, f"<outline>\n{outline}\n</outline>\n\nWrite the blog post."
        )

    async def improve_draft(self, outline: str, draft: str, feedback: str) -> str:
        return await self._write(
            WRITER,
            f"<outline>\n{outline}\n</outline>\n\n<draft>\n{draft}\n</draft>\n\n"
            f"<feedback>\n{feedback}\n</feedback>\n\n"
            "Rewrite the draft so that it follows the feedback. Keep what is already good.",
        )

    async def evaluate(self, outline: str, draft: str) -> Evaluation:
        """Decide whether the draft is good enough. The LLM answers, and code decides."""
        words = len(draft.split())
        if not MIN_WORDS <= words <= MAX_WORDS:
            return Evaluation(
                needs_improvement=True,
                feedback=f"The draft has {words} words. Write 150 to 250 words.",
            )
        points = split_outline(outline)
        missing = [point for point in points if not await self.is_covered(point, draft)]
        if missing:
            listed = "\n".join(f"- {point}" for point in missing)
            return Evaluation(
                needs_improvement=True, feedback=f"These points are missing or unclear:\n{listed}"
            )
        return Evaluation(
            needs_improvement=False, feedback=f"Outline points covered: {len(points)}."
        )

    async def is_covered(self, point: str, draft: str) -> bool:
        """Ask about one point at a time. A small model gets a whole list wrong."""
        question = f"<draft>\n{draft}\n</draft>\n\nPoint: {point}"
        completion = await ask_for_json(
            self.client,
            self.model,
            [{"role": "system", "content": EVALUATOR}, {"role": "user", "content": question}],
            "coverage",
            Coverage.model_json_schema(),
            None if self.temperature is None else 0,  # A review should not vary.
        )
        answer = (completion.choices[0].message.content or "") if completion.choices else ""
        try:
            return Coverage.model_validate_json(answer).covered
        except ValidationError as exc:
            raise GenerationError("The model did not return a usable review. Try again.") from exc

    async def write_linkedin_post(self, draft: str) -> str:
        return await self._write(LINKEDIN_WRITER, f"<blog-post>\n{draft}\n</blog-post>")

    async def describe_picture(self, draft: str) -> str:
        """Reuse the Images tab's free step. Drawing the picture would need a paid key."""
        result = await describe_image(
            self.client,
            self.model,
            Article(title=None, text=draft),
            max_attempts=3,
            temperature=self.temperature,
        )
        return result.description

    async def _write(self, system: str, user: str) -> str:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        text = await ask_for_text(self.client, self.model, messages, self.temperature)
        text = remove_code_fence(text)
        if not text:
            raise GenerationError("The model returned an empty text. Try again.")
        return text


def split_outline(outline: str) -> list[str]:
    """One point per line, without bullets or numbers in front."""
    lines = (re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip() for line in outline.splitlines())
    return [line for line in lines if line]


def remove_code_fence(text: str) -> str:
    """Models sometimes wrap Markdown in a ``` block, although only the text was asked for."""
    fenced = re.fullmatch(r"```\w*\n(.*?)\n?```", text.strip(), re.DOTALL)
    return (fenced.group(1) if fenced else text).strip()
