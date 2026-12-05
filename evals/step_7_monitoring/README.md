# Step 7: Observability (Langfuse)

Every request is traced end to end: latency per stage, retrieved chunks, prompts, token counts. Screenshots and analysis: [monitor.md](monitor.md).

```mermaid
flowchart TD
    Q[User request] --> R[financial_qa_query]
    R --> RT[router_node]
    R --> AG[financial_agent_graph]
    AG --> T1[tool_search_financial_docs] --> HR[hybrid_retrieval]
    AG --> T2[tool_get_document_page]
    AG --> GA[groq_generate_answer]
    R --> LF[(Langfuse)]
```

| Span | Records |
|---|---|
| `financial_qa_query` | User, prompt version, end-to-end latency |
| `router_node`, `financial_agent_graph`, `graph_*` | Route choice and each agent node |
| `tool_*` | Tool calls (search, page lookup) |
| `hybrid_retrieval` | Retrieved chunk ids, scores, pages |
| `groq_generate_answer` | Prompt, context, answer, model, tokens |

If Langfuse keys are missing, every `@observe` becomes a no-op and the app keeps working.

## Verify

```powershell
# from backend/
uv run python ..\evals\step_7_monitoring\verify_tracing.py
```

```env
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
```

Code: [`observability/tracer.py`](../../backend/app/observability/tracer.py).
