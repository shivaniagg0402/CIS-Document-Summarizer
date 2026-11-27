
# AI Document Summarizer

A small FastAPI service that extracts text from PDF files and creates concise,
structured summaries with Google's Gemini API.

## What it does

- Accepts text-based PDF files through an HTTP API.
- Extracts text and page count with PyMuPDF.
- Splits long documents at paragraph boundaries, with a configurable overlap.
- Summarizes chunks concurrently with a bounded number of Gemini requests.
- Combines section summaries into one document-level summary.
- Returns JSON or a downloadable Word document.
- Includes unit tests for PDF extraction and text chunking.

> Scanned PDFs that contain only images are not OCR-processed in this version.
> The service reports this clearly rather than sending empty text to Gemini.

## Project structure

```text
ai-document-summarizer/
├── app/
│   ├── __init__.py
│   ├── chunking.py
│   ├── config.py
│   ├── errors.py
│   ├── main.py
│   ├── pdf_reader.py
│   └── summarizer.py
├── tests/
│   ├── test_chunking.py
│   └── test_pdf_reader.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.10+
- A Google Gemini API key from Google AI Studio

## Run locally

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Gemini

Copy `.env.example` to `.env` and add your API key:

```env
GEMINI_API_KEY=your_actual_api_key
GEMINI_MODEL=gemini-2.5-flash
```

Do not commit `.env` or expose your API key in GitHub.

### 4. Start the API

```bash
uvicorn app.main:app --reload
```

Open the interactive API documentation at:

http://127.0.0.1:8000/docs

## API endpoints

### Health check

```http
GET /health
```

### Summarize a PDF as JSON

```http
POST /summarize
Content-Type: multipart/form-data
```

The form field name is `file`.

Example with curl:

```bash
curl -X POST "http://127.0.0.1:8000/summarize" \
  -F "file=@sample.pdf"
```

Example response:

```json
{
  "filename": "sample.pdf",
  "pages": 12,
  "characters_extracted": 28450,
  "chunks_processed": 3,
  "summary": "..."
}
```

### Download a Word summary

```bash
curl -X POST "http://127.0.0.1:8000/summarize/docx" \
  -F "file=@sample.pdf" \
  --output document-summary.docx
```

## How the summarization flow works

1. The API checks the file extension and upload size.
2. PyMuPDF extracts selectable text from each PDF page.
3. The chunker groups paragraphs up to a configurable character limit. A short
   tail of the previous chunk is repeated in the next chunk to preserve context.
4. Gemini summarizes each chunk. An asyncio semaphore limits concurrent calls,
   so a large document cannot create an unlimited burst of requests.
5. If the document has multiple chunks, Gemini produces a final summary from
   the section summaries.

The chunk limit is measured in **characters**, not tokens. It is a practical
application-level limit; it should not be described as exact Gemini token
counting.

## Run tests

```bash
pytest -q
```

The tests do not call Gemini and do not require an API key.

## Configuration

| Variable | Default | Purpose |
|---|---:|---|
| `GEMINI_API_KEY` | empty | Gemini Developer API key |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Model identifier |
| `MAX_UPLOAD_MB` | `15` | Maximum upload size |
| `CHUNK_MAX_CHARS` | `12000` | Maximum chunk length |
| `CHUNK_OVERLAP_CHARS` | `600` | Context carried into next chunk |
| `MAX_PARALLEL_REQUESTS` | `3` | Concurrent Gemini calls |
| `GEMINI_MAX_RETRIES` | `3` | Attempts per Gemini request |

## Current limitations

- Only PDFs with selectable text are supported.
- This is a starter API, not a production deployment.
- There is no authentication, persistent job queue, database, or rate limiting.
- Character-based chunking is not the same as model-token-based chunking.
- Gemini API usage may incur charges or be subject to account quotas.

## Before deploying

Add authentication, request throttling, structured logging, monitoring, background
jobs for large files, and a retention policy for uploaded documents. Review the
provider's data handling terms before processing confidential material.
