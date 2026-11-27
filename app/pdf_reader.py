
from io import BytesIO

import fitz

from app.errors import DocumentError


def extract_pdf_text(pdf_bytes: bytes) -> tuple[str, int]:
    """Extract text from a PDF and return (text, page_count)."""
    if not pdf_bytes:
        raise DocumentError("The uploaded file is empty.")

    try:
        with fitz.open(stream=BytesIO(pdf_bytes), filetype="pdf") as document:
            if document.is_encrypted:
                raise DocumentError("Password-protected PDFs are not supported.")

            page_text = [page.get_text("text").strip() for page in document]
            text = "\n\n".join(part for part in page_text if part)
            page_count = document.page_count
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError("The file is not a valid or readable PDF.") from exc

    if not text.strip():
        raise DocumentError(
            "No selectable text was found. Scanned PDFs need OCR before summarization."
        )

    return text, page_count
