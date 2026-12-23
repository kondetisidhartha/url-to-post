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


class LLMStatus(BaseModel):
    model: str
    local: bool = Field(description="True when the LLM runs on this computer")
    running: bool
    model_ready: bool = Field(description="False when the model still has to be downloaded")
    key_missing: bool = Field(default=False, description="True when LLM_API_KEY must be set")
    can_start: bool = Field(default=False, description="True when this page may start Ollama")
    can_stop: bool = Field(default=False, description="True when this page may stop Ollama")


class Party(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(description="Company or person name")
    address: str | None = Field(description="Full address: street, postcode, city and country")
    tax_id: str | None = Field(description="Tax or VAT identification number")


class Invoice(BaseModel):
    """The exact JSON shape the LLM must return. Anything not on the invoice must be null."""

    model_config = ConfigDict(extra="forbid")

    vendor: Party = Field(description="Who issued the invoice and gets paid")
    customer: Party = Field(description="Who the invoice is billed to")
    invoice_number: str | None = Field(description="Invoice number, exactly as printed")
    date: str | None = Field(description="Invoice date, exactly as printed")
    currency: str | None = Field(description="Three-letter currency code, such as USD or EUR")
    subtotal: float | None = Field(description="Amount before tax")
    tax: float | None = Field(description="Tax as an amount of money, never the percentage rate")
    total_amount: float | None = Field(description="Final amount to pay, including tax")


class SavedInvoice(BaseModel):
    id: int
    filename: str
    invoice: Invoice
    unverified: list[str] = Field(description="Fields that failed a check against the PDF")
