"""Read the text of an uploaded PDF, and explain clearly when that is impossible."""

from io import BytesIO

from pypdf import PdfReader

from ..core.errors import InvalidFileError

MAX_PAGES = 20


def read_pdf_text(content: bytes, max_chars: int) -> str:
    if b"%PDF-" not in content[:1024]:
        raise InvalidFileError("That file is not a PDF.")
    try:
        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted and not reader.decrypt(""):
            raise InvalidFileError("That PDF is protected with a password.")
        if len(reader.pages) > MAX_PAGES:
            raise InvalidFileError(f"That PDF has more than {MAX_PAGES} pages.")
        text = "\n".join(page.extract_text() for page in reader.pages).strip()
    except InvalidFileError:
        raise
    except Exception as exc:  # Damaged files make pypdf fail in many different ways.
        raise InvalidFileError("That PDF is damaged and cannot be read.") from exc
    if not text:
        raise InvalidFileError("That PDF has no text. Scanned images are not supported.")
    if len(text) > max_chars:
        raise InvalidFileError("That PDF has too much text for one invoice.")
    return text
