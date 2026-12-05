# Hybrid Search

Vector search finds meaning. BM25 finds exact terms. Using both avoids missing either.

| | Strong at | Weak at |
|---|---|---|
| Vector (pgvector, or Chroma locally) | Paraphrases ("profitability" and "gross margin") | Exact years, tickers, codes |
| BM25 (`rank-bm25`) | Exact words, numbers, table headers | Synonyms |

```mermaid
flowchart LR
    Q[Query] --> V[Vector top 15]
    Q --> B[BM25 top 15]
    V --> M[Merge by chunk id]
    B --> M
    M --> R[Rerank to top 5]
```

| Detail | Value |
|---|---|
| Candidates per branch | 15 (agent tool default) |
| Merge | By chunk `id`; chunks found by both keep `vector_score` and `bm25_score` |
| `retrieval_sources` | `["vector"]`, `["bm25"]` or both |
| BM25 | `BM25Okapi` over the user's chunks, tokens `[a-z0-9]+`, scores above 0 only |

BM25 scores rarer terms higher, rewards repeated terms, and favors shorter chunks.
