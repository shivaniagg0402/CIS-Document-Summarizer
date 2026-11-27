
import pytest

from app.chunking import split_text


def test_empty_text_returns_no_chunks():
    assert split_text("   \n\n  ") == []


def test_short_text_stays_in_one_chunk():
    text = "First paragraph.\n\nSecond paragraph."
    assert split_text(text) == [text]


def test_chunks_respect_maximum_size():
    paragraphs = [f"Paragraph {i}. " + ("word " * 35) for i in range(8)]
    chunks = split_text("\n\n".join(paragraphs), max_chars=500, overlap_chars=50)
    assert len(chunks) > 1
    assert all(len(chunk) <= 500 for chunk in chunks)


def test_overlap_carries_context_forward():
    paragraphs = [f"Paragraph {i}: " + ("context " * 12) for i in range(6)]
    chunks = split_text("\n\n".join(paragraphs), max_chars=300, overlap_chars=60)
    assert len(chunks) > 1
    assert any(chunks[index - 1][-30:] in chunks[index] for index in range(1, len(chunks)))


def test_invalid_overlap_is_rejected():
    with pytest.raises(ValueError):
        split_text("Some text", max_chars=100, overlap_chars=100)
