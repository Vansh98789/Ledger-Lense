# Vector store

Chunk text, metadata and 384-dim embeddings. Function list and schema: [db README](../../../app/db/README.md).

The backend is chosen at call time by `chroma_integration.py`, which every caller imports from:

| Backend | When it is used | Where data lives |
|---|---|---|
| **pgvector** | `DATABASE_URL` is Postgres (Neon), or `VECTOR_BACKEND=pgvector` | Table `document_chunks` in the same database |
| Chroma Cloud | `CHROMA_API_KEY` is set | Chroma Cloud |
| Local Chroma | Default with SQLite | `backend/chroma_db/` |

Order of precedence: `VECTOR_BACKEND`, then `CHROMA_API_KEY`, then the type of `DATABASE_URL`.

## pgvector details

| Item | Value |
|---|---|
| Table | `document_chunks`, primary key `(collection, id)` |
| Embedding column | `vector(384)`, set by `EMBEDDING_DIM` in `pgvector_store.py` |
| Similarity | Cosine distance, score = `1 - distance` (same as Chroma) |
| Search | Exact, no ANN index. Every query is limited to one user's rows first |
| Setup | `CREATE EXTENSION vector` and table creation run at startup (`init_vector_store`) |
| Re-upsert | Same `doc_id` and chunk index overwrites the row, so no duplicates |

Changing the embedding model changes the vector size. Update `EMBEDDING_DIM` and re-ingest every document.

## Tenant isolation

Every read and delete filters on `user_id` (and optional `doc_ids`) in all backends. `user_id` comes from the JWT.
