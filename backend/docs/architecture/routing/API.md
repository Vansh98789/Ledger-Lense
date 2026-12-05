# API

All routes except `/health` and `/api/auth/*` need `Authorization: Bearer <jwt>`. `user_id` always comes from the token, never from the request body.

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| POST | `/api/auth/signup` | Create user (bcrypt), returns `{message, email}` with 201 |
| POST | `/api/auth/signin` | Returns `{access_token, token_type}` |
| POST | `/api/documents/upload` | Validate, save, queue ingestion, return 202 + `doc_id` |
| GET | `/api/documents/` | List the user's documents |
| GET | `/api/documents/{doc_id}/status` | `QUEUED`, `EXTRACTING`, `COMPLETED` or `FAILED` |
| POST | `/api/chat/` | Ask a question, returns answer, confidence, citations, `trace_id` |
| GET | `/api/chat/history` | Full message history |
| POST | `/api/chat/feedback` | Rating `+1` or `-1` linked to a Langfuse trace |

## Upload flow

```mermaid
sequenceDiagram
    participant C as Client
    participant API as /upload
    participant S as Storage
    participant BG as Background task
    C->>API: PDF
    API->>API: check .pdf, %PDF- header, 25 MB max
    API->>S: save users/{user_id}/docs/{doc_id}/{name}
    API-->>C: 202 + doc_id (QUEUED)
    BG->>S: load PDF
    BG->>BG: ingest_document, status EXTRACTING
    BG->>BG: COMPLETED or FAILED + error_message
    C->>API: poll /status
```
