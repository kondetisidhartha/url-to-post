"""Requests, responses and LLM output for images."""

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class DescriptionRequest(BaseModel):
    url: HttpUrl = Field(examples=["http://paulgraham.com/greatwork.html"])


class LLMDescription(BaseModel):
    """The exact JSON shape the LLM must return. The idea comes first, so the picture fits it."""

    model_config = ConfigDict(extra="forbid")

    main_idea: str = Field(description="The article's main idea in one short sentence")
    description: str = Field(description="What the picture shows, in two or three sentences")


class DescriptionResponse(LLMDescription):
    source_title: str | None


class ImageRequest(BaseModel):
    description: str = Field(min_length=1, max_length=1000)


class ImageStatus(BaseModel):
    """What the page needs to know before it offers to create an image."""

    key_missing: bool
    model: str
    price: str
