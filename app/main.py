
from contextlib import asynccontextmanager
from io import BytesIO
from typing import Annotated

from docx import Document
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.chunking import split_text
from app.config import get_settings
from app.errors import DocumentError, SummarizationError
from app.pdf_reader import extract_pdf_text
from app.summarizer import GeminiSummarizer


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.summarizer = None
    if settings.gemini_api_key:
        app.state.summarizer = GeminiSummarizer(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            max_parallel_requests=settings.max_parallel_requests,
            max_retries=settings.gemini_max_retries,
        )
    yield
    if app.state.summarizer is not None:
        await app.state.summarizer.close()


app = FastAPI(
    title="AI Document Summarizer",
    description="Summarize text-based PDF documents with Google Gemini.",
    version="1.0.0",
    lifespan=lifespan,
)


async def _summarize_upload(file: UploadFile) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    pdf_bytes = await file.read(max_bytes + 1)
    if len(pdf_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File is larger than the {settings.max_upload_mb} MB limit.",
        )

    try:
        text, page_count = extract_pdf_text(pdf_bytes)
    except DocumentError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    chunks = split_text(
        text,
        max_chars=settings.chunk_max_chars,
        overlap_chars=settings.chunk_overlap_chars,
    )

    summarizer = app.state.summarizer
    if summarizer is None:
        raise HTTPException(
            status_code=503,
            detail="Gemini is not configured. Add GEMINI_API_KEY to your .env file.",
        )

    try:
        summary = await summarizer.summarize(chunks)
    except SummarizationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "filename": file.filename,
        "pages": page_count,
        "characters_extracted": len(text),
        "chunks_processed": len(chunks),
        "summary": summary,
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/summarize")
async def summarize_pdf(
    file: Annotated[UploadFile, File(description="A text-based PDF document")],
) -> dict:
    return await _summarize_upload(file)


@app.post("/summarize/docx")
async def summarize_pdf_to_docx(
    file: Annotated[UploadFile, File(description="A text-based PDF document")],
) -> StreamingResponse:
    result = await _summarize_upload(file)

    document = Document()
    document.add_heading("Document Summary", level=0)
    document.add_paragraph(f"Source: {result['filename']}")
    document.add_paragraph(
        f"Pages: {result['pages']} | Chunks processed: {result['chunks_processed']}"
    )

    for line in result["summary"].splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            document.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=2)
        elif line.startswith(("- ", "* ")):
            document.add_paragraph(line[2:], style="List Bullet")
        else:
            document.add_paragraph(line)

    output = BytesIO()
    document.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ),
        headers={"Content-Disposition": 'attachment; filename="document-summary.docx"'},
    )
