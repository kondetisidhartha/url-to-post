"""Reading the sample PDFs, checking values, and the invoice endpoints. Only the LLM is faked."""

import json
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import AsyncOpenAI

from url_to_post import main
from url_to_post.core.config import Settings, get_settings
from url_to_post.core.errors import InvalidFileError
from url_to_post.core.llm import get_llm_client
from url_to_post.invoices.amounts import find_amounts, simplify_money
from url_to_post.invoices.pdf import read_pdf_text

SAMPLES = Path(__file__).parents[2] / "samples" / "invoices"
US = (SAMPLES / "01-office-supplies-us.pdf").read_bytes()
US_ANSWER = {
    "vendor": {
        "name": "Maple & Finch Office Supply LLC",
        "address": "480 Example Avenue, Suite 12, Portland, OR 97200, USA",
        "tax_id": "00-1234567",
    },
    "customer": {
        "name": "Harborview Dental Group",
        "address": "15 Sample Street, Seattle, WA 98100, USA",
        "tax_id": "00-7654321",
    },
    "invoice_number": "INV-2026-0417",
    "date": "March 14, 2026",
    "currency": "USD",
    "subtotal": 1248.5,
    "tax": 99.88,
    "total_amount": 1348.38,
}


@pytest.fixture
def client(tmp_path):
    """The app with a temporary database and an LLM that gives each answer in turn."""

    def build(*answers, address="127.0.0.1", **settings):
        remaining = list(answers)

        def llm(_):
            answer = remaining.pop(0)
            content = answer if isinstance(answer, str) else json.dumps(answer)
            message = {"role": "assistant", "content": content}
            return httpx.Response(200, json={"choices": [{"index": 0, "message": message}]})

        values = Settings(_env_file=None, invoice_db_path=str(tmp_path / "test.db"), **settings)
        main.app.dependency_overrides[get_settings] = lambda: values
        main.app.dependency_overrides[get_llm_client] = lambda: AsyncOpenAI(
            base_url="http://llm.test/v1",
            api_key="test",
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(llm)),
        )
        return TestClient(main.app, base_url="http://localhost:8000", client=(address, 5000))

    yield build
    main.app.dependency_overrides.clear()


def upload(client, content=US, name="invoice.pdf", **options):
    return client.post("/api/invoices", files={"file": (name, content)}, **options)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("01-office-supplies-us", "INV-2026-0417"),
        ("02-druckerei-de", "Musterdruck Beispiel GmbH"),
        ("03-freelancer-no-tax", "PE-031"),
        ("04-cloud-services-two-pages", "Amount due (CAD) $1,017.00"),
    ],
)
def test_reads_sample_pdfs(name, expected):
    assert expected in read_pdf_text((SAMPLES / f"{name}.pdf").read_bytes(), 8_000)


@pytest.mark.parametrize(
    ("content", "max_chars", "reason"),
    [
        (b"just text", 8_000, "not a PDF"),
        (b"%PDF-1.7 broken", 8_000, "damaged"),
        ((SAMPLES / "05-scan-without-text.pdf").read_bytes(), 8_000, "no text"),
        (US, 100, "too much text"),
    ],
    ids=["not-pdf", "damaged", "scan", "too-long"],
)
def test_explains_unreadable_files(content, max_chars, reason):
    with pytest.raises(InvalidFileError, match=reason):
        read_pdf_text(content, max_chars)


@pytest.mark.parametrize(
    ("text", "amount"),
    [
        ("$1,348.38", "1348.38"),
        ("1.487,50 EUR", "1487.50"),
        ("1'234.50", "1234.50"),
        ("1,250", "1250"),
        ("1.234.567,89", "1234567.89"),
        ("7", "7"),
    ],
)
def test_reads_amount_styles(text, amount):
    assert Decimal(amount) in find_amounts(text)


def test_simplifies_money_but_not_dates_or_quantities():
    text = "02.05.2026 | 500 x 1,90 = 950,00 | 1.487,50 EUR | $1,348.38 | 1'234.50 | 1,250"
    expected = "02.05.2026 | 500 x 1.90 = 950.00 | 1487.50 EUR | $1348.38 | 1234.50 | 1,250"
    assert simplify_money(text) == expected


def test_extracts_saves_and_lists(client):
    app = client(US_ANSWER)
    response = upload(app, name="march.pdf")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["invoice"] == US_ANSWER
    assert data["filename"] == "march.pdf"
    assert data["unverified"] == []
    assert app.get("/api/invoices").json() == [data]


def test_flags_values_that_are_not_in_the_pdf(client):
    wrong = US_ANSWER | {"invoice_number": "INV-9999", "total_amount": 1448.38}
    data = upload(client(wrong, wrong, wrong)).json()
    assert data["unverified"] == ["invoice_number", "total_amount"]


@pytest.mark.parametrize("tax", [8, 10], ids=["tax-rate", "unrelated-number"])
def test_retries_when_the_tax_is_wrong(client, tax):
    """8 is only printed as a percentage. 10 is printed as a quantity, but does not add up."""
    data = upload(client(US_ANSWER | {"tax": tax}, US_ANSWER)).json()
    assert data["invoice"]["tax"] == 99.88
    assert data["unverified"] == []


def test_checks_the_sum_when_the_tax_is_missing(client):
    data = upload(client(US_ANSWER | {"subtotal": 756.0, "tax": None}, US_ANSWER)).json()
    assert data["invoice"]["subtotal"] == 1248.5


def test_asks_again_when_the_total_is_missing(client):
    data = upload(client(US_ANSWER | {"total_amount": None}, US_ANSWER)).json()
    assert data["invoice"]["total_amount"] == 1348.38


def test_keeps_the_best_answer(client):
    worse = US_ANSWER | {"invoice_number": "X", "date": "never"}
    better = US_ANSWER | {"invoice_number": "X"}
    data = upload(client(worse, better, worse)).json()
    assert data["invoice"] == better
    assert data["unverified"] == ["invoice_number"]


def test_treats_filler_answers_as_missing(client):
    answer = US_ANSWER | {
        "customer": {"name": "Harborview Dental Group", "address": "", "tax_id": "N/A"}
    }
    data = upload(client(answer)).json()
    assert data["invoice"]["customer"]["tax_id"] is None
    assert data["invoice"]["customer"]["address"] is None
    assert data["unverified"] == []


def test_same_file_replaces_its_earlier_result(client):
    app = client(US_ANSWER | {"date": None}, US_ANSWER)
    upload(app)
    upload(app)
    saved = app.get("/api/invoices").json()
    assert [item["invoice"]["date"] for item in saved] == ["March 14, 2026"]


def test_retries_broken_json_then_gives_up(client):
    assert upload(client("not json", US_ANSWER)).status_code == 200
    app = client(*["not json"] * 3)
    response = upload(app)
    assert response.status_code == 502
    assert "No invoice data" in response.json()["detail"]


def test_refuses_large_files(client):
    response = upload(client(max_pdf_bytes=1_000_000), US + b" " * 1_000_000)
    assert response.status_code == 422
    assert "over 1 MB" in response.json()["detail"]


def test_invoices_are_private_to_this_computer(client):
    other = client(address="192.168.1.20")
    assert other.get("/api/invoices").status_code == 403
    assert upload(other).status_code == 403
    evil = {"origin": "https://evil.example"}
    assert upload(client(), headers=evil).status_code == 403
