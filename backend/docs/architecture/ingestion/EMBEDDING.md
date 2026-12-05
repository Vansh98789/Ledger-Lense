# Embedding

| Setting | Value |
|---|---|
| Library | `fastembed` (ONNX, no PyTorch) |
| Model | `BAAI/bge-small-en-v1.5` |
| Dimensions | 384 |
| Cost | Local, no API, no rate limit |

| Function (`app/embedding.py`) | Use |
|---|---|
| `embed_texts(texts, batch_size=64)` | Chunks at ingestion |
| `embed_query(query)` | One question (applies the BGE query prefix) |
| `get_embedding_model()` | Lazy singleton, warmed at server startup |

Vectors are weak on exact years, tickers and line-item codes, so retrieval pairs them with BM25: [HYBRID](../retrieval/HYBRID.md).
