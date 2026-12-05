# Data Layer

Two stores: **SQL** for users, documents and chat, **Chroma** for chunk vectors.

| Store | Holds | Local default | Production |
|---|---|---|---|
| SQL (`postgres.py`) | Users, documents, chat | SQLite `ledgerlens.db` | Neon PostgreSQL via `DATABASE_URL` |
| Vectors (`chroma_integration.py`) | Chunk text, embeddings, metadata | `chroma_db/` on disk | Chroma Cloud via `CHROMA_*` |
| PDFs (`../storage.py`) | Raw files | `data/uploads/` | Cloudflare R2 via `R2_*` |

## SQL schema

```mermaid
erDiagram
    users ||--o{ documents : owns
    users ||--o{ chat_sessions : has
    users ||--o{ chat_messages : writes
    chat_sessions ||--o{ chat_messages : contains

    users {
        string id PK
        string email UK
        text password_hash
        datetime created_at
    }
    documents {
        string id PK
        string user_id FK
        string filename
        text storage_key
        string status
        text error_message
        datetime created_at
    }
    chat_sessions {
        string id PK
        string user_id FK
        text summary
        datetime last_summarized_at
        datetime created_at
    }
    chat_messages {
        string id PK
        string session_id FK
        string user_id FK
        string role
        text content
        string confidence
        text citations
        datetime created_at
    }
```

| Table | Key columns | Notes |
|---|---|---|
| `users` | `email` (unique, indexed) | bcrypt hash, UUID string ids |
| `documents` | `user_id` (FK, cascade), `status` | `storage_key` = `users/{user_id}/docs/{doc_id}/{filename}` |
| `chat_sessions` | `user_id` (FK, cascade), `summary` | One rolling summary per user session |
| `chat_messages` | `session_id`, `user_id` (FKs, cascade) | `citations` is a JSON string; `role` is `user` or `assistant` |

All foreign keys use `ON DELETE CASCADE`. Deleting a user removes their documents and chats.

## Document status

```mermaid
stateDiagram-v2
    [*] --> QUEUED: upload accepted
    QUEUED --> EXTRACTING: background task starts
    EXTRACTING --> COMPLETED: chunks stored
    EXTRACTING --> FAILED: error saved to error_message
```
