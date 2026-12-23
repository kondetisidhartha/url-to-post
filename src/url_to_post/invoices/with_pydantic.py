"""Structured output with Pydantic: one Python class is the schema, the parser and the type.

The SDK turns the Invoice class into a strict JSON Schema, sends it, and turns the answer back
into an Invoice object. Compare it with with_json_schema.py, which does all of that by hand.
"""

from openai import AsyncOpenAI

from ..core.llm import explain_llm_errors
from .extractor import AskForInvoice, Messages
from .schemas import Invoice


def ask_with_pydantic(client: AsyncOpenAI, model: str, temperature: float | None) -> AskForInvoice:
    options = {} if temperature is None else {"temperature": temperature}

    async def ask(messages: Messages) -> Invoice:
        with explain_llm_errors(model):
            response = await client.responses.parse(
                model=model,
                input=messages,
                text_format=Invoice,
                **options,
            )
        if response.output_parsed is None:  # For example, when the model refuses to answer.
            raise ValueError("The response has no answer.")
        return response.output_parsed

    return ask
