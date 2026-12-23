from pydantic import BaseModel, Field, HttpUrl


class PostRequest(BaseModel):
    url: HttpUrl = Field(examples=["http://paulgraham.com/greatwork.html"])
    variants: int = Field(default=2, ge=1, le=3, description="How many different posts to write")


class LLMDraft(BaseModel):
    """The exact JSON shape the LLM must return."""

    key_points: list[str] = Field(description="3 to 5 short facts taken from the article")
    posts: list[str] = Field(description="The finished X posts, each with a different angle")


class Post(BaseModel):
    text: str
    length: int = Field(description="Length as counted by X (limit 280)")


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class PostResponse(BaseModel):
    source_title: str | None
    key_points: list[str]
    posts: list[Post]
    model: str
    attempts: int
    usage: Usage
