# Frontend Architecture

A thin Next.js client over the FastAPI backend. It handles auth, document upload with live status, and cited Q&A with user feedback. Retrieval, reranking and generation live in the backend ([root README](../../README.md)).

## Stack

| Concern | Choice |
|---|---|
| Framework | Next.js 16 (App Router), React 19, TypeScript |
| Styling | Tailwind CSS 4, theme tokens in `globals.css` |
| State | React hooks, local to each page |
| Data | Native `fetch` through one typed wrapper (`lib/api.ts`) |

## System context

```mermaid
flowchart LR
    U[User] --> FE[Next.js frontend]
    FE -- "REST + Bearer JWT" --> BE[FastAPI backend]
    BE --> RAG[Hybrid retrieval, rerank, Groq LLM]
    BE --> LF[Langfuse tracing]
    BE -- "answer, citations, trace_id" --> FE
    FE -- "thumbs up/down + trace_id" --> BE
```

The `trace_id` links each user rating to the exact Langfuse trace that produced the answer. This is the client side of the feedback loop (eval Step 8).

## Structure and routes

| Route | File | Access | Purpose |
|---|---|---|---|
| `/` | `app/page.tsx` | Public | Landing page |
| `/auth/signin`, `/auth/signup` | `app/auth/*/page.tsx` | Public | Login and registration |
| `/dashboard` | `app/dashboard/page.tsx` | Signed in | Upload PDFs, track indexing |
| `/chat` | `app/chat/page.tsx` | Signed in | Ask questions, view citations, rate answers |

Shared code: `components/Logo.tsx` and `lib/api.ts` (all network calls and session handling).

## Key flows

### Upload and ingestion status

```mermaid
stateDiagram-v2
    [*] --> QUEUED: upload accepted
    QUEUED --> EXTRACTING
    EXTRACTING --> COMPLETED
    EXTRACTING --> FAILED
```

The dashboard polls every 2 seconds while any document is `QUEUED` or `EXTRACTING`, and stops on its own when none are. Only `COMPLETED` documents can be opened in chat.

### Chat and feedback

```mermaid
sequenceDiagram
    participant U as User
    participant C as Chat page
    participant B as Backend

    U->>C: Select documents, ask question
    C->>B: POST /api/chat/ (query, doc_ids)
    B-->>C: answer, confidence, citations, trace_id
    C-->>U: Answer with page citations
    U->>C: Thumbs up / down
    C->>B: POST /api/chat/feedback (trace_id, rating)
```

## API client

One `request<T>()` function handles the base URL (`NEXT_PUBLIC_API_URL`), the `Authorization: Bearer` header, multipart uploads, and error messages taken from the backend `detail` field.

| Function | Endpoint |
|---|---|
| `signup` / `signin` | `POST /api/auth/signup`, `/signin` |
| `uploadDocument` | `POST /api/documents/upload` |
| `listDocuments` / `getDocumentStatus` | `GET /api/documents/`, `/{id}/status` |
| `chat` | `POST /api/chat/` |
| `submitFeedback` | `POST /api/chat/feedback` |
