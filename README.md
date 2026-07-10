# ⚖️ Legal AI Judgment Analyzer

A **production-ready FastAPI backend** for analyzing Pakistani court judgments using a dual-LLM pipeline (Azure OpenAI GPT-5 primary + Google Gemini 2.5 Flash fallback). Supports digital PDFs, scanned PDFs (multimodal vision), DOCX, TXT, and raw text — and returns fully structured JSON with per-field confidence scores.

---

## 📑 Table of Contents

- [Features](#-features)
- [Architecture Overview](#-architecture-overview)
- [Project Structure](#-project-structure)
- [Extracted Fields](#-extracted-fields)
- [API Reference](#-api-reference)
- [LLM Provider Strategy](#-llm-provider-strategy)
- [Document Processing Pipeline](#-document-processing-pipeline)
- [Configuration & Environment Variables](#-configuration--environment-variables)
- [Getting Started](#-getting-started)
  - [Local Development](#local-development)
  - [Docker](#docker)
- [Running Tests](#-running-tests)
- [Tech Stack](#-tech-stack)

---

## ✨ Features

- **Multi-format ingestion** — Digital PDF, Scanned PDF, DOCX, TXT, and raw text
- **Scanned PDF (OCR-free)** — Pages are rendered as images and processed via multimodal LLM vision, no OCR dependency
- **Dual-LLM with automatic fallback** — Azure OpenAI GPT-5 is the primary provider; Gemini 2.5 Flash kicks in automatically on failure
- **Two-stage document validation** — Fast rule-based check followed by optional LLM semantic validation for borderline documents
- **Structured extraction** — Returns 18+ legal fields including parties, advocates, ratio decidendi, statutes, and more
- **Per-field confidence scores** — Every extracted field has a floating-point confidence score (0.0–1.0)
- **JSON self-repair** — Malformed or markdown-wrapped LLM responses are automatically repaired before parsing
- **Request-level log correlation** — Each request gets a UUID that propagates through every log line
- **Process time header** — Every HTTP response includes `X-Process-Time-Ms` for latency tracking
- **Docker-ready** — Single-command containerized deployment with health checks

---

## 🏗 Architecture Overview

```
Client Request
      │
      ▼
┌─────────────────────────────────┐
│    FastAPI App  (app/main.py)   │
│    CORS · Timing · Error Handler│
└────────────────┬────────────────┘
                 │  POST /api/v1/analyze
                 ▼
┌─────────────────────────────────┐
│  Route Handler  (analyze.py)    │
│  • Input validation             │
│  • File size / extension check  │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  JudgmentAnalyzerService        │  (services/analyzer.py)
│  1. Detect document type        │
│  2. Extract text                │
│  3. Validate (rule + LLM)       │
│  4. LLM extraction              │
│  5. JSON repair & parse         │
│  6. Map to typed response       │
└────────────────┬────────────────┘
        ┌────────┴──────────┐
        ▼                   ▼
┌──────────────┐    ┌──────────────────┐
│ FileExtractor│    │  LLMOrchestrator │
│ (extractor)  │    │  (llm/orchestrat)│
│ • Type detect│    │  • Azure (primary│
│ • PDF classify    │  • Gemini (fallba│
│ • Text extract    └──────────────────┘
└──────────────┘
```

---

## 📁 Project Structure

```
legal-ai-judgment-analyzer/
├── app/
│   ├── main.py                     # FastAPI app, middleware, routes
│   ├── api/
│   │   └── v1/
│   │       └── routes/
│   │           └── analyze.py      # POST /api/v1/analyze endpoint
│   ├── config/
│   │   └── settings.py             # Pydantic-settings config (reads .env)
│   ├── core/
│   │   └── logging.py              # Structured logging + TimingLogger
│   ├── llm/
│   │   ├── base.py                 # BaseLLMProvider abstract class
│   │   ├── azure_provider.py       # Azure OpenAI GPT-5 (text + multimodal)
│   │   ├── gemini_provider.py      # Google Gemini 2.5 Flash (text + multimodal)
│   │   └── orchestrator.py         # Retry logic & Azure → Gemini fallback
│   ├── models/
│   │   ├── request.py              # DocumentType enum
│   │   └── response.py             # JudgmentAnalysisResponse, ConfidenceScores, etc.
│   ├── prompts/
│   │   └── builder.py              # System prompts + extraction/validation prompt builders
│   ├── services/
│   │   ├── analyzer.py             # Main orchestration service (6-step pipeline)
│   │   ├── classifier.py           # Rule-based judgment classifier
│   │   ├── extractor.py            # Multi-format text extractor + PDF type detector
│   │   └── validator.py            # Rule-based validation logic
│   └── utils/
│       └── json_repair.py          # Malformed JSON auto-repair utility
├── logs/                           # Mounted log volume (Docker)
├── test_azure.py                   # Azure provider integration test
├── Dockerfile                      # Python 3.12-slim production image
├── docker-compose.yml              # Service definition with health checks
├── requirements.txt                # Python dependencies
└── .env                            # Environment variables (not committed)
```

---

## 📋 Extracted Fields

Every successful analysis returns a `JudgmentAnalysisResponse` with the following structured fields:

| Field | Type | Description |
|---|---|---|
| `court_name` | `string` | Full official court name |
| `case_number` | `list[string]` | All case / petition / appeal numbers |
| `case_type` | `list[string]` | e.g. Writ Petition, Civil Appeal, Criminal Appeal |
| `bench_size` | `integer \| null` | Number of judges on the bench |
| `judges_names` | `list[string]` | Full names of all judges |
| `author_judge` | `string \| null` | Judge who authored the judgment |
| `parties.petitioner` | `list[string]` | All petitioner / appellant names |
| `parties.respondent` | `list[string]` | All respondent / appellee names |
| `advocates.petitioner_advocates` | `list[string]` | Advocates appearing for petitioners |
| `advocates.respondent_advocates` | `list[string]` | Advocates appearing for respondents |
| `jurisdiction_classification` | `string \| null` | Original / Appellate / Revisional / Constitutional |
| `constitutional_articles` | `list[string]` | Constitutional articles / provisions cited |
| `statutes_rules` | `list[string]` | Acts, Ordinances, Rules, SROs cited |
| `evidences` | `list[string]` | Key pieces of evidence mentioned |
| `court_observations` | `list[string]` | Significant court observations |
| `ratio_decidendi` | `list[string]` | Binding legal reasoning / principle |
| `obiter_dicta` | `list[string]` | Non-binding judicial observations |
| `references` | `list[string]` | Cited cases with citations (PLD, SCMR, PLJ, etc.) |
| `final_decision` | `string \| null` | Final order summary (allowed, dismissed, remanded, etc.) |
| `confidence_scores` | `ConfidenceScores` | Per-field confidence (0.0–1.0) + overall average |

---

## 🔌 API Reference

### `POST /api/v1/analyze`

Analyze a Pakistani court judgment document.

**Request** — `multipart/form-data`

| Parameter | Type | Required | Description |
|---|---|---|---|
| `file` | `UploadFile` | One of these | PDF, DOCX, or TXT file (max 50 MB) |
| `raw_text` | `string` | One of these | Raw judgment text as a form field |

> At least one of `file` or `raw_text` must be provided.

**Responses**

| Status | Description |
|---|---|
| `200` | Successful — returns `JudgmentAnalysisResponse` or `InvalidDocumentResponse` |
| `400` | Bad request — missing input or unsupported file type |
| `413` | File exceeds 50 MB limit |
| `500` | Internal server error |

**`InvalidDocumentResponse`** — returned (with HTTP 200) when the document is determined not to be a Pakistani court judgment:

```json
{
  "status": "invalid_document",
  "message": "Uploaded document is not a Pakistani court judgment."
}
```

**Example `curl` call**

```bash
# Upload a PDF file
curl -X POST http://localhost:8000/api/v1/analyze \
  -F "file=@judgment.pdf"

# Send raw text
curl -X POST http://localhost:8000/api/v1/analyze \
  -F "raw_text=IN THE SUPREME COURT OF PAKISTAN..."
```

### `GET /health`

Simple health check endpoint.

```json
{
  "status": "healthy",
  "app": "legal-ai-judgment-analyzer",
  "version": "1.0.0"
}
```

### Interactive Docs

| URL | Tool |
|---|---|
| `http://localhost:8000/docs` | Swagger UI |
| `http://localhost:8000/redoc` | ReDoc |
| `http://localhost:8000/openapi.json` | OpenAPI schema |

---

## 🤖 LLM Provider Strategy

The `LLMOrchestrator` implements a **primary + automatic fallback** strategy:

```
1. Try Azure OpenAI GPT-5
   └── Retry up to LLM_MAX_RETRIES times on failure
         │
         ▼ (all retries exhausted)
2. Fall back to Google Gemini 2.5 Flash
         │
         ▼ (Gemini also fails)
3. Raise RuntimeError — both providers unavailable
```

**Azure OpenAI** (`app/llm/azure_provider.py`)
- Model: `gpt-5.1-chat` (deployment name configurable via env)
- API version: `2025-04-01-preview`
- Uses `max_completion_tokens` (GPT-5 specific — `max_tokens` is rejected)
- Multimodal: renders each PDF page as a 2× scaled PNG and sends as base64 image_url

**Google Gemini** (`app/llm/gemini_provider.py`)
- Model: `gemini-2.5-flash`
- Multimodal: sends the full PDF binary as `inline_data` (native PDF support, no page conversion needed)

---

## 🔄 Document Processing Pipeline

```
Upload (file or raw_text)
        │
        ▼
[Step 1] Detect Document Type
   • RAW_TEXT  — no file, raw_text provided
   • TXT       — .txt extension
   • DOCX      — .docx extension
   • DIGITAL_PDF — .pdf with avg >50 chars/page
   • SCANNED_PDF — .pdf with avg ≤50 chars/page
        │
        ▼
[Step 2] Extract Text
   • RAW_TEXT / TXT / DOCX / DIGITAL_PDF → extract text string
   • SCANNED_PDF → returns None (multimodal LLM handles it)
        │
        ▼
[Step 3] Validate Document
   • SCANNED_PDF → skip validation (trust multimodal LLM)
   • Others:
       ├─ Rule-based check (fast keyword/pattern matching)
       │   ├─ Pass  → accepted
       │   ├─ Borderline (score > 0.10) → LLM semantic validation
       │   │       └─ is_judgment + confidence >= 0.5 → accepted
       │   └─ Fail  → return InvalidDocumentResponse
        │
        ▼
[Step 4] LLM Extraction
   • SCANNED_PDF → orchestrator.complete_multimodal()
   • Others      → orchestrator.complete_text()
        │
        ▼
[Step 5] JSON Repair & Parse
   • Strip markdown fences, fix truncation, handle encoding
        │
        ▼
[Step 6] Map to Typed Response
   • Safe mapping to JudgmentAnalysisResponse (never crashes)
```

---

## ⚙️ Configuration & Environment Variables

All configuration is managed via `.env` and read by `pydantic-settings`.

### `.env` Reference

```env
# ── Azure OpenAI ─────────────────────────────────────────────
AZURE_OPENAI_API_KEY=<your-azure-key>
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-5.1-chat
AZURE_OPENAI_API_VERSION=2025-04-01-preview
AZURE_MAX_COMPLETION_TOKENS=7000

# ── Google Gemini ─────────────────────────────────────────────
GEMINI_API_KEY=<your-gemini-key>
GEMINI_MODEL=gemini-2.5-flash
GEMINI_MAX_TOKENS=8000
GEMINI_TEMPERATURE=0.3

# ── App Settings ──────────────────────────────────────────────
DEBUG=false
HOST=0.0.0.0
PORT=8000
MAX_FILE_SIZE_MB=50
LLM_MAX_RETRIES=2
LLM_TIMEOUT=120
LLM_MAX_TOKENS=16000
SCANNED_PDF_TEXT_THRESHOLD=50
```

| Variable | Default | Description |
|---|---|---|
| `AZURE_OPENAI_API_KEY` | *(required)* | Azure API key |
| `AZURE_OPENAI_ENDPOINT` | *(required)* | Azure resource endpoint URL |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | `gpt-5.1-chat` | Azure deployment name |
| `AZURE_OPENAI_API_VERSION` | `2025-04-01-preview` | Azure API version |
| `GEMINI_API_KEY` | *(required)* | Google AI Studio API key |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `DEBUG` | `false` | Enable debug logging |
| `MAX_FILE_SIZE_MB` | `50` | Max upload file size in MB |
| `LLM_MAX_RETRIES` | `2` | Azure retry attempts before Gemini fallback |
| `LLM_TIMEOUT` | `120` | HTTP timeout for LLM calls (seconds) |
| `LLM_MAX_TOKENS` | `16000` | Max tokens for LLM response |
| `SCANNED_PDF_TEXT_THRESHOLD` | `50` | Avg chars/page below which PDF is treated as scanned |

---

## 🚀 Getting Started

### Prerequisites

- Python **3.12+**
- `pip`
- (Optional) Docker & Docker Compose for containerized deployment

### Local Development

**1. Clone the repository**
```bash
git clone https://github.com/<your-org>/legal-ai-judgment-analyzer.git
cd legal-ai-judgment-analyzer
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Set up environment variables**
```bash
# Copy the example and fill in your keys
cp .env.example .env   # or create .env manually
```

**5. Run the development server**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`.

---

### Docker

**Build and start**
```bash
docker-compose up --build
```

**Stop**
```bash
docker-compose down
```

The container:
- Runs on port `8000`
- Mounts `./logs` to `/app/logs` for persistent logs
- Runs health checks every 30s against `GET /health`
- Restarts automatically unless explicitly stopped
- Runs as a non-root user (`appuser`) for security

---

## 🧪 Running Tests

An Azure provider integration test is included at the project root:

```bash
python test_azure.py
```

This test directly exercises the `AzureOpenAIProvider` to verify connectivity and response parsing before deploying.

---

## 🛠 Tech Stack

| Component | Technology |
|---|---|
| **Framework** | FastAPI 0.115.5 |
| **Server** | Uvicorn 0.32.1 |
| **Data Validation** | Pydantic v2 + pydantic-settings |
| **PDF Processing** | PyMuPDF (fitz) 1.25.1, pdfplumber 0.11.4 |
| **DOCX Processing** | python-docx 1.1.2 |
| **HTTP Client** | httpx 0.28.1 (async) |
| **Primary LLM** | Azure OpenAI GPT-5 (`gpt-5.1-chat`) |
| **Fallback LLM** | Google Gemini 2.5 Flash |
| **Containerization** | Docker + Docker Compose |
| **Python Version** | 3.12 |

---

## 📄 License

This project is developed as part of an academic Final Year Project (FYP). All rights reserved.