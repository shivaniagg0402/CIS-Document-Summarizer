
import fitz
import pytest

from app.errors import DocumentError
from app.pdf_reader import extract_pdf_text


def make_pdf(text: str) -> bytes:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    content = document.tobytes()
    document.close()
    return content


def test_extracts_text_and_page_count():
    text, pages = extract_pdf_text(make_pdf("Quarterly report"))
    assert "Quarterly report" in text
    assert pages == 1


def test_rejects_invalid_pdf():
    with pytest.raises(DocumentError):
        extract_pdf_text(b"not a pdf")


def test_rejects_empty_or_image_only_pdf():
    document = fitz.open()
    document.new_page()
    content = document.tobytes()
    document.close()

    with pytest.raises(DocumentError):
        extract_pdf_text(content)
