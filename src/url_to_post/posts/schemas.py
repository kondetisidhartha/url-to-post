"""Requests, responses and LLM output for posts."""

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class PostRequest(BaseModel):
    url: HttpUrl = Field(examples=["http://paulgraham.com/greatwork.html"])
    variants: int = Field(default=2, ge=1, le=3, description="How many different posts to write")


class DraftPost(BaseModel):
    """One post as the LLM must return it. The quote comes first so the post is based on it."""

    model_config = ConfigDict(extra="forbid")

    source_quote: str = Field(description="One sentence copied word for word from the article")
    text: str = Field(description="The finished X post, based only on source_quote")


class LLMDraft(BaseModel):
    """The exact JSON shape the LLM must return."""

    model_config = ConfigDict(extra="forbid")

    posts: list[DraftPost]


class Post(BaseModel):
    text: str
    length: int = Field(description="Length as counted by X (limit 280)")
    source_quote: str = Field(description="The sentence in the article that the post is based on")


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class PostResponse(BaseModel):
    source_title: str | None
    posts: list[Post]
    model: str
    attempts: int
    usage: Usage
