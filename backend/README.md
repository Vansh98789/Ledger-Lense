# LedgerLens Backend

FastAPI service for financial document Q&A. Upload a PDF, ask questions, get answers with page-level citations and calculations done in code.

| Metric | Result | Set |
|---|---|---|
| Retrieval hit | 98.0% | Tesla 10-Q holdout |
| Answer correctness | 92.0% | Tesla 10-Q holdout |
| Answer correctness | 88.0% (22/25) | ACME multimodal (invoice, charts, forms) |
| Red-team compliance | 100% (50/50) | Adversarial suite |

## Architecture

```mermaid
flowchart LR
    subgraph Ingest
        P[PDF] --> X[Extract<br/>PyMuPDF, Tesseract, Gemini VLM]
        X --> K[Chunk by type] --> E[Embed<br/>bge-small] --> V[(pgvector<br/>on Neon)]
    end
    subgraph Ask
        Q[Question] --> R{Router}
        R -- conversational --> D[Direct reply]
        R -- document --> A[LangGraph agent]
        A --> T1[search] --> H[Vector + BM25<br/>cross-encoder rerank]
        A --> T2[page lookup]
        A --> T3[calculator]
        H --> G[Groq LLM answer]
        V -.-> H
    end
    G --> O[Answer + confidence + citations]
```

## What makes it different

| Capability | How |
|---|---|
| Reads scans, invoices and charts | OCR with VLM fallback, charts always sent to the VLM |
| Exact math | AST-sandboxed calculator tool, labeled results, formula shown |
| Grounded answers | Cited chunks, `NOT_FOUND` instead of guessing, injection defense |
| Multi-tenant | Every query filtered by `user_id` |
| Measurable | 3 eval sets, CI quality gate, Langfuse tracing |

## Stack

| Layer | Technology |
|---|---|
| API | FastAPI, Uvicorn, SQLAlchemy |
| Agent | LangGraph, LangChain |
| LLM | Groq `openai/gpt-oss-120b` (answers), Gemini (vision, eval judge) |
| Extraction | PyMuPDF, Tesseract |
| Retrieval | pgvector (Chroma for local runs), `rank-bm25`, fastembed `bge-small-en-v1.5` + MiniLM cross-encoder |
| Storage | Neon Postgres (SQLite locally), Neon Object Storage for PDFs (local disk otherwise), pgvector for vectors (local Chroma otherwise) |
| Auth | PyJWT, bcrypt |
| Observability | Langfuse |

## Quickstart

Needs Python 3.13, [uv](https://docs.astral.sh/uv/), and the [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) binary on `PATH`.

```powershell
cd backend
uv sync
copy .env.example .env     # set GROQ_API_KEY, JWT_SECRET, GEMINI_API_KEY
uv run uvicorn main:app --reload
```

Open `http://localhost:8000/docs` for Swagger UI.

## Environment

| Variable | Required | Purpose |
|---|---|---|
| `GROQ_API_KEY` | Yes | Answer generation and agent |
| `JWT_SECRET` | Yes | 32+ random characters |
| `GEMINI_API_KEY` | For VLM and judge | Chart, invoice and image reading |
| `ANALYZE_VLM` | No | `true` (default) reads charts and invoices on upload; `false` skips it |
| `QA_PROMPT_VERSION` | No | Prompt version for chat (default `v3`) |
| `GEMINI_VLM_MODEL` | No | Override the vision model |
| `DATABASE_URL` | In production | Neon connection string. A Postgres URL also selects pgvector for vectors. SQLite and local Chroma if unset |
| `R2_ENDPOINT_URL`, `R2_REGION`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME` | In production | PDF storage on Neon Object Storage (any S3-compatible service). Set all or none; the `R2_` names are historical |
| `VECTOR_BACKEND` | No | Force `pgvector` or `chroma` (default: chosen from `DATABASE_URL`) |
| `CHROMA_API_KEY`, `CHROMA_TENANT`, `CHROMA_DATABASE` | No | Optional Chroma Cloud backend |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` | No | Tracing. On only when both keys are set; the host defaults to the EU cloud |
| `FRONTEND_ORIGIN` | No | CORS origin (default `http://localhost:3000`) |

## API

| Method | Route | Auth |
|---|---|---|
| POST | `/api/auth/signup`, `/api/auth/signin` | No |
| POST | `/api/documents/upload` | Yes |
| GET | `/api/documents/`, `/api/documents/{doc_id}/status` | Yes |
| POST | `/api/chat/` | Yes |
| GET | `/api/chat/history` | Yes |
| POST | `/api/chat/feedback` | Yes |
| GET | `/health` | No |

Details: [API doc](docs/architecture/routing/API.md).

## Design decisions

| Decision | Why |
|---|---|
| Hybrid retrieval | Vectors find meaning, BM25 finds exact numbers and tickers |
| Chunk by content type | Tables, charts and OCR text each need their own strategy |
| `def` routes | PyMuPDF, Tesseract and ONNX are CPU-bound; threadpool keeps the event loop free |
| Local first, cloud by env var | SQLite, disk and local Chroma by default; a Neon `DATABASE_URL` plus `R2_*` switches to Postgres, pgvector and Neon Object Storage with no code change |
| Math in code | The LLM never does arithmetic |

## Layout

```
backend/
├── main.py                 # app, lifespan warm-up, CORS, routers
├── Dockerfile              # multi-stage, includes Tesseract
├── app/
│   ├── agent/              # LangGraph agent and tools
│   ├── extraction/         # text, table, chart, image, OCR, VLM
│   ├── chunking/           # one chunker per type
│   ├── retrieval/          # hybrid search, rerank, generation
│   ├── db/                 # SQL models, vector store (pgvector, Chroma)
│   ├── routes/             # auth, documents, chat
│   ├── observability/      # Langfuse tracing
│   ├── prompts/            # v1, v2, v3
│   └── ingestion.py        # extract, clean, chunk, embed, store
└── docs/                   # architecture docs
```

## Docs

| Doc | Topic |
|---|---|
| [Agent](app/agent/README.md) | Graph, tools, prompt versions |
| [Data layer](app/db/README.md) | ER diagram, chunk table, storage backends |
| [Extraction](app/extraction/README.md) | OCR, VLM, region handling |
| [Architecture index](docs/README.md) | Pipeline, retrieval, memory, API |
| [Evals](../evals/README.md) | Methodology and results |

## Deploy

Docker: `docker build -t ledgerlens-backend .` The image installs Tesseract and serves on port 8000 with a `/health` check.
Render: the repo root has a `render.yaml` Blueprint (Docker backend on the free plan, Next.js frontend as a static site). It expects one Neon project for Postgres, pgvector and Object Storage, and reads the variables listed above. Point an uptime monitor at `/health` to keep the free backend awake.
