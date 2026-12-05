# Step 7: Monitoring Evidence

Traces were captured from the live pipeline in Langfuse Cloud. Setup and span list: [README](README.md).

## Where time goes

Measured on one Tesla revenue question (single-shot pipeline, as captured at Step 7):

| Span | Latency | Share |
|---|---:|---:|
| `financial_qa_query` (total) | 6.58 s | 100% |
| `hybrid_retrieval` | 4.74 s | 72% |
| `groq_generate_answer` | 0.93 s | 14% |

**Finding:** retrieval and reranking (CPU cross-encoder) cost more than the LLM. Options: cache top-k results or run the cross-encoder on a GPU.

## Screenshots

| View | What it shows |
|---|---|
| ![Traces list](results/monitor_1.png) | One root trace per user query |
| ![Waterfall](results/monitor_2.png) | Parent-child span tree with latency |
| ![Generation span](results/monitor_3.png) | Prompt, context, answer, citations, confidence |
| ![Retrieval span](results/monitor_4.png) | Chunk ids, blended scores, pages |
| ![Timeline](results/monitor_5.png) | Gantt view of span timing |
| ![Dashboard A](results/monitor_6.png) | Aggregate dashboard |
| ![Dashboard B](results/monitor_7.png) | Aggregate dashboard |

## What to watch in production

| Signal | Reading |
|---|---|
| p50 / p95 latency per span | Where to optimize |
| `NOT_FOUND` rate | A spike means out-of-scope questions or an ingestion gap |
| Input vs output tokens | Context size and cost per query |
| Chunks used vs retrieved | Retrieval noise |
| Thumbs-down per trace | Feeds [Step 8](../step_8_feedback_loop/README.md) |
| Refused attacks | Feeds [Step 9](../step_9_safety/README.md) |

## Expected verification output

```
Langfuse credentials detected. Tracing is ACTIVE.
Query: What was Tesla's total revenue in Q3 2024?
Answer: 25,182 million USD   Confidence: HIGH   Citations: 2
Trace uploaded.
```

Spans added since this capture (agent graph, tools, router) are listed in the [README](README.md); the screenshots predate them.
