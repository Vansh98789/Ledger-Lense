# Retrieval and Answer Generation

```mermaid
flowchart LR
    Q[Question] --> H[hybrid_search<br/>vector + BM25]
    H --> R[rerank_chunks<br/>cross-encoder + BM25 blend]
    R --> G[generate_answer<br/>Groq LLM]
    G --> O[answer, confidence, citations]
```

| Step | Detail |
|---|---|
| `hybrid_search` | See [HYBRID](HYBRID.md) |
| `rerank_chunks` | `Xenova/ms-marco-MiniLM-L-6-v2` score + 0.35 × BM25 normalized to [0, 1], keep top 5 |
| `generate_answer` | `openai/gpt-oss-120b` on Groq, JSON output, prompt `qa_v{n}.txt` |

## Entry points (`app/retrieval/__init__.py`)

| Function | Returns |
|---|---|
| `retrieve(query, user_id, doc_ids)` | Top 5 chunks |
| `answer_question(query, user_id, doc_ids, prompt_version)` | Runs the [agent](../../../app/agent/README.md), then the answer |

## Response

```json
{ "answer": "Revenue was USD 142.3 million in Q3.",
  "confidence": "HIGH",
  "citations": [{ "chunk_id": "doc_1_4", "page_number": 3, "chunk_type": "table",
                  "bbox": [54.0, 180.0, 490.0, 220.0], "rerank_score": 2.16 }],
  "retrieved_chunks": ["..."] }
```

| Confidence | Meaning |
|---|---|
| `HIGH`, `MEDIUM`, `LOW` | Strength of the grounding |
| `NOT_FOUND` | Context lacks the answer; no chunks skips the LLM call |
| `CONVERSATIONAL` | Non-document reply |
