# Step 7: Production Observability & Tracing (Langfuse)

## 1. Overview
Step 7 instruments the entire LedgerLens RAG pipeline with distributed telemetry using **Langfuse**. It captures end-to-end request latencies, retrieval chunks, token counts, and costs.

---

## 2. Monitored Choke Points

```text
financial_qa_query (Root Trace)
  │
  ├── hybrid_retrieval (Search Span)
  │     • Captures: search query, top_k, retrieved chunk IDs & page numbers
  │
  └── groq_generate_answer (Generation Span)
        • Captures: system prompt, formatted context, completion, model name, tokens, latency
```

---

## 3. Quickstart Verification

To test tracing locally:
```powershell
backend\.venv\Scripts\python.exe evals\step_7_monitoring\verify_tracing.py
```

### Environment Configuration:
Add your free project credentials in `backend/.env`:
```env
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
```

*Note: If credentials are not set, the pipeline runs in graceful fallback mode without crashing.*
