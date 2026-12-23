"""What the page needs to know about the LLM."""

from pydantic import BaseModel, Field


class LLMStatus(BaseModel):
    model: str
    local: bool = Field(description="True when the LLM runs on this computer")
    running: bool
    model_ready: bool = Field(description="False when the model still has to be downloaded")
    key_missing: bool = Field(default=False, description="True when LLM_API_KEY must be set")
    can_start: bool = Field(default=False, description="True when this page may start Ollama")
    can_stop: bool = Field(default=False, description="True when this page may stop Ollama")
