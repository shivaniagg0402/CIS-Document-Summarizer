
import re


def _split_long_paragraph(paragraph: str, limit: int) -> list[str]:
    """Split an unusually long paragraph without exceeding the character limit."""
    sentences = re.split(r"(?<=[.!?])\s+", paragraph.strip())
    pieces: list[str] = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if len(sentence) > limit:
            if current:
                pieces.append(current)
                current = ""
            for start in range(0, len(sentence), limit):
                pieces.append(sentence[start : start + limit])
            continue

        candidate = f"{current} {sentence}".strip()
        if len(candidate) <= limit:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = sentence

    if current:
        pieces.append(current)

    return pieces


def split_text(
    text: str,
    max_chars: int = 12000,
    overlap_chars: int = 600,
) -> list[str]:
    """
    Split text on paragraph boundaries where possible.

    A short tail from the previous chunk is carried into the next chunk to
    reduce the chance that context is lost at a boundary. Character limits
    are used as a practical approximation, not as a token count.
    """
    if max_chars < 100:
        raise ValueError("max_chars must be at least 100")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("overlap_chars must be between 0 and max_chars - 1")

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if not paragraphs:
        return []

    units: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) <= max_chars:
            units.append(paragraph)
        else:
            units.extend(_split_long_paragraph(paragraph, max_chars))

    chunks: list[str] = []
    current = ""

    for unit in units:
        candidate = f"{current}\n\n{unit}".strip()
        if len(candidate) <= max_chars:
            current = candidate
            continue

        if current:
            chunks.append(current)

        if overlap_chars and current:
            tail = current[-overlap_chars:].strip()
            current = f"{tail}\n\n{unit}".strip()
            if len(current) > max_chars:
                current = unit
        else:
            current = unit

    if current:
        chunks.append(current)

    return chunks
