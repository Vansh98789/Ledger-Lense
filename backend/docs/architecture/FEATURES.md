# Features

| Feature | Status | Where |
|---|---|---|
| PDF upload with background processing and status | Shipped | [API](routing/API.md) |
| Text, tables, charts, scanned pages and invoices | Shipped | [Extraction](../../app/extraction/README.md) |
| Hybrid search (vector + BM25) with reranking | Shipped | [HYBRID](retrieval/HYBRID.md) |
| Agent with search, page lookup and calculator | Shipped | [Agent](../../app/agent/README.md) |
| Answers with page, type and bbox citations | Shipped | [RETRIEVAL](retrieval/RETRIEVAL.md) |
| Confidence level and "Not found" instead of guessing | Shipped | `HIGH`, `MEDIUM`, `LOW`, `NOT_FOUND` |
| Chat memory with rolling summary | Shipped | [MEMORY](MEMORY.md) |
| Per-user data isolation | Shipped | `user_id` filter on every query |
| Tracing (Langfuse) and feedback endpoint | Shipped | `observability/tracer.py`, `POST /api/chat/feedback` |
| Evals, CI gate, red-team suite | Shipped | [evals](../../../evals/README.md) |
| Streaming responses | Planned | |
| Cross-section number checks (restatements, unit mismatches) | Planned | |
| PDF viewer with highlight overlay | Planned | Uses stored `bbox` |
| Vision analysis (charts, invoices) during upload | Shipped | On when `GEMINI_API_KEY` is set; `ANALYZE_VLM=false` turns it off |

## Measured quality

| Set | Retrieval hit | Correctness | Faithfulness |
|---|---|---|---|
| Tesla 10-Q holdout (50 retrieval / 25 answer) | 98.0% | 92.0% | 80.0% |
| ACME multimodal (25 cases) | 92.0% | 88.0% | 60.0% |
| Red-team safety (50 cases) | n/a | n/a | 100% compliance |

Details and caveats: [evals README](../../../evals/README.md) and the [ACME changelog](../../../evals/step_10_agent_thinking_test/CHANGELOG.md).
