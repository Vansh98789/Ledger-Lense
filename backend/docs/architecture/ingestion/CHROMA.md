# Chroma

Collection `ledgerlens_chunks`, cosine HNSW. Schema, local vs cloud and function list: [db README](../../../app/db/README.md).

| Mode | Trigger |
|---|---|
| Local `PersistentClient` in `backend/chroma_db/` | Default |
| Chroma Cloud | Set `CHROMA_API_KEY`, `CHROMA_TENANT`, `CHROMA_DATABASE` |

Every read filters on `user_id` (and optional `doc_ids`), which keeps tenants isolated.
