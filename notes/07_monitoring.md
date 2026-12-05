# Step 7: Production Observability

**Result:** every question is traced end to end in **Langfuse**, with latency per stage and token counts per generation.

| Span | Records |
|---|---|
| `financial_qa_query` (root) | User, session, total latency |
| `hybrid_retrieval` | Vector and BM25 candidates, reranked pages, search latency |
| `groq_generate_answer` | Prompt version, context, completion, token counts |

- **Fail-safe:** if Langfuse keys are missing, tracing becomes a no-op and the app keeps working.
- **Where:** `@observe` decorators on `retrieve()`, `answer_question()` and `generate_answer()`.

**Links:** [tracer](../backend/app/observability/tracer.py) · [verify script](../evals/step_7_monitoring/verify_tracing.py) · [monitoring doc](../evals/step_7_monitoring/monitor.md) · [trace screenshots](../evals/step_7_monitoring/results/)

**Verify:** `python evals/step_7_monitoring/verify_tracing.py`
