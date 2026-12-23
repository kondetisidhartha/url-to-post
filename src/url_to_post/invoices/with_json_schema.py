"""Structured output, the manual way: a hand-written JSON Schema and a plain HTTP request.

This shows what happens underneath an SDK. Compare it with with_pydantic.py, which gets the
same result with much less code.
"""

import json

import httpx

from ..core.errors import LLMUnavailableError
from .extractor import AskForInvoice, Messages
from .schemas import Invoice


def _text(description: str) -> dict:
    # Allowing null lets the model say "not on the invoice" instead of inventing a value.
    return {"type": ["string", "null"], "description": description}


def _number(description: str) -> dict:
    return {"type": ["number", "null"], "description": description}


def _object(**properties: dict) -> dict:
    # Strict mode requires both of these on every object: all keys, and no extra keys.
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


PARTY_SCHEMA = _object(
    name=_text("Company or person name"),
    address=_text("Full address: street, postcode, city and country"),
    tax_id=_text("Tax or VAT identification number"),
)
INVOICE_SCHEMA = _object(
    vendor=PARTY_SCHEMA | {"description": "Who issued the invoice and gets paid"},
    customer=PARTY_SCHEMA | {"description": "Who the invoice is billed to"},
    invoice_number=_text("Invoice number, exactly as printed"),
    date=_text("Invoice date, exactly as printed"),
    currency=_text("Three-letter currency code, such as USD or EUR"),
    subtotal=_number("Amount before tax"),
    tax=_number("Tax as an amount of money, never the percentage rate"),
    total_amount=_number("Final amount to pay, including tax"),
)

ERRORS = {
    401: "The LLM provider rejected the API key. Check LLM_API_KEY in the .env file.",
    404: "The model was not found. With Ollama, download it with: ollama pull <model>",
    429: "The LLM rate limit or credit limit was reached.",
}


def ask_with_json_schema(
    client: httpx.AsyncClient, model: str, temperature: float | None
) -> AskForInvoice:
    async def ask(messages: Messages) -> Invoice:
        body = {
            "model": model,
            "input": messages,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "invoice",
                    "strict": True,
                    "schema": INVOICE_SCHEMA,
                }
            },
        }
        if temperature is not None:
            body["temperature"] = temperature
        try:
            response = await client.post("/responses", json=body)
        except httpx.TimeoutException as exc:
            raise LLMUnavailableError("The LLM took too long to answer.") from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(
                "Cannot reach the LLM. If you use Ollama, check that it is running."
            ) from exc
        if response.is_error:
            status = response.status_code
            raise LLMUnavailableError(ERRORS.get(status, f"The LLM returned HTTP {status}."))
        # The answer is only text at this point: parse the JSON, then check its types.
        return Invoice.model_validate(json.loads(find_answer(response.json())))

    return ask


def find_answer(response: dict) -> str:
    """Find the answer text. It is not always first: reasoning models put other items before it."""
    for item in response.get("output", []):
        if item.get("type") == "message":
            for part in item.get("content", []):
                if part.get("type") == "output_text":
                    return part["text"]
    raise ValueError("The response has no answer text.")
