# Backend Docs

| Doc | Covers |
|---|---|
| [PIPELINE](architecture/PIPELINE.md) | End-to-end system: ingestion and question answering |
| [FEATURES](architecture/FEATURES.md) | What is shipped, planned, and measured |
| [MEMORY](architecture/MEMORY.md) | Chat memory and rolling summaries |
| [INGESTION](architecture/ingestion/INGESTION.md) | Extract, clean, chunk, embed, store |
| [DOCUMENT_EXTRACTION](architecture/ingestion/DOCUMENT_EXTRACTION.md) | Per-content-type extractors |
| [CHUNKING](architecture/ingestion/CHUNKING.md) | Chunk rules by type |
| [EMBEDDING](architecture/ingestion/EMBEDDING.md) | Embedding model and API |
| [VECTOR_STORE](architecture/ingestion/VECTOR_STORE.md) | Vector store: pgvector (Neon), Chroma |
| [RETRIEVAL](architecture/retrieval/RETRIEVAL.md) | Retrieve, rerank, generate |
| [HYBRID](architecture/retrieval/HYBRID.md) | Vector + BM25 merge |
| [ROUTER](architecture/routing/ROUTER.md) | Conversational vs agent routing |
| [API](architecture/routing/API.md) | REST endpoints and auth |

Component READMEs: [agent](../app/agent/README.md), [db](../app/db/README.md), [extraction](../app/extraction/README.md).
Evaluation: [evals](../../evals/README.md).
