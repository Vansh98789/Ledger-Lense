# Pipeline

## System overview

```mermaid
flowchart LR
    subgraph Ingest[Ingestion, background task]
        U[PDF upload] --> ST[(Storage<br/>disk or Neon Object Storage)]
        U --> EX[Extract] --> CL[Clean] --> CH[Chunk] --> EM[Embed] --> VS[(Vectors<br/>pgvector on Neon)]
    end
    subgraph Ask[Question answering]
        Q[Question] --> RT{Router}
        RT -- conversational --> CV[Direct answer]
        RT -- document --> AG[Agent<br/>search, page, calculator]
        AG --> HS[Hybrid search<br/>vector + BM25]
        HS --> RR[Cross-encoder rerank]
        RR --> GN[Generate JSON answer]
        VS -.-> HS
    end
    GN --> RES[Answer + confidence + citations]
    CV --> RES
```

## Ingestion

| Stage | Output | Detail |
|---|---|---|
| Upload | `documents` row, `QUEUED`, HTTP 202 | PDF check, 25 MB cap, saved under `users/{user_id}/docs/{doc_id}/` |
| Extract | Typed items | Scanned pages use OCR with VLM fallback; digital pages use tables, charts, images, text |
| Clean | Fewer items | Drops empties, per-page duplicates, text overlapping tables or charts by 70% or more |
| Chunk | Chunks with bbox | One strategy per type, see [CHUNKING](ingestion/CHUNKING.md) |
| Embed | 384-dim vectors | `BAAI/bge-small-en-v1.5` |
| Store | Vector upsert | pgvector on Neon (local Chroma with SQLite), see [VECTOR_STORE](ingestion/VECTOR_STORE.md). Scoped by `user_id` and `doc_id` |

Status: `QUEUED`, `EXTRACTING`, `COMPLETED` or `FAILED` (with `error_message`).

## Question answering

| Stage | Detail |
|---|---|
| Route | `router_node`: `CONVERSATIONAL` or `AGENT` |
| Search | 15 vector + 15 BM25 candidates, merged by chunk id |
| Rerank | `Xenova/ms-marco-MiniLM-L-6-v2` score + 0.35 × normalized BM25, keep 5 |
| Generate | Groq `openai/gpt-oss-120b`, JSON: `answer`, `confidence`, `used_chunk_indices` |
| Respond | Citations built from the chunks the model used |

Every query is filtered by `user_id`. Models load once at startup.
