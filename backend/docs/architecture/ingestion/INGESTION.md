# Ingestion

`ingest_document(pdf_source, doc_id, user_id, analyze_vlm=False)` in `app/ingestion.py`.

```mermaid
flowchart LR
    A[PDF bytes or path] --> B[extract_data]
    B --> C[clean_extracted_items]
    C --> D[chunk_document_items]
    D --> E[embed_texts]
    E --> F[upsert_chunks]
```

| Step | Doc | Output |
|---|---|---|
| `extract_data` | [DOCUMENT_EXTRACTION](DOCUMENT_EXTRACTION.md) | Typed items with bbox |
| `clean_extracted_items` | this page | Drops empty items, per-page duplicates, text overlapping tables or charts by 70% or more |
| `chunk_document_items` | [CHUNKING](CHUNKING.md) | Chunks per type |
| `embed_texts` | [EMBEDDING](EMBEDDING.md) | 384-dim vectors |
| `upsert_chunks` | [VECTOR_STORE](VECTOR_STORE.md) | Stored by `user_id` and `doc_id` |

Returns `doc_id`, `user_id`, `extracted_count`, `cleaned_count`, `chunk_count`, `upserted_count`. It returns zero counts early if nothing survives a stage.

Re-running is safe: chunk ids are `{doc_id}_{index}`, so upserts overwrite.
