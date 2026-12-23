"""Requests, LLM output and progress events for the workflow."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Pattern = Literal["sequential", "repeat", "conditional", "parallel"]


class WorkflowRequest(BaseModel):
    outline: str = Field(min_length=20, max_length=2000)


class Coverage(BaseModel):
    """The LLM's answer about one outline point."""

    model_config = ConfigDict(extra="forbid")

    covered: bool


class Evaluation(BaseModel):
    needs_improvement: bool
    feedback: str


class Event(BaseModel):
    """One line of progress, sent to the page as soon as it happens."""

    type: Literal["started", "finished", "failed", "result"]
    step: int | None = None
    pattern: Pattern | None = None
    title: str | None = None
    at: float = Field(description="Seconds since the workflow started")
    text: str | None = None
    article: str | None = None
    linkedin_post: str | None = None
    picture: str | None = None
