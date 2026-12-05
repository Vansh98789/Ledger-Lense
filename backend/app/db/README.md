# Data Layer

Three stores. In production all three live in one Neon project: **SQL** for users, documents and chat, **vectors** for chunk text and embeddings (pgvector), and **object storage** for the PDFs.

| Store | Holds | Local default | Production |
|---|---|---|---|
| SQL (`postgres.py`) | Users, documents, chat | SQLite `ledgerlens.db` | Neon Postgres via `DATABASE_URL` |
| Vectors (`chroma_integration.py`, `pgvector_store.py`) | Chunk text, embeddings, metadata | `chroma_db/` on disk (Chroma) | pgvector table `document_chunks` in the same Neon database |
| PDFs (`../storage.py`) | Raw files | `data/uploads/` | Neon Object Storage via `R2_*` |

A Postgres `DATABASE_URL` selects pgvector automatically. `VECTOR_BACKEND` or `CHROMA_API_KEY` override that. Details: [vector store doc](../../docs/architecture/ingestion/VECTOR_STORE.md).

`DATABASE_URL` is normalized in `postgres.py`, so `postgres://` and `postgresql://` URLs from Neon both work. All code that opens its own database connection (background ingestion, chat summary) uses that normalized value.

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

## Vector table (pgvector)

Created at startup on Postgres (`init_vector_store`), after `CREATE EXTENSION vector`. It is not part of the SQL models above.

| Column | Type | Notes |
|---|---|---|
| `collection`, `id` | string (composite key) | `id` is `{doc_id}_{chunk_index}`; re-ingesting overwrites |
| `doc_id`, `user_id` | string | Every query filters on `user_id` first |
| `chunk_index`, `page_number` | integer | Order within a document, and page for the page-lookup tool |
| `chunk_type`, `bbox`, `meta_json`, `content` | string / JSON text | Same fields the Chroma backend stores |
| `embedding` | `vector(384)` | `bge-small-en-v1.5`; change `EMBEDDING_DIM` if the model changes |

Search is exact cosine distance with no ANN index. That is fine while each user's slice is small; add an HNSW index if tables grow large.
