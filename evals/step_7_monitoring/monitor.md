# Step 7: Production Observability — Langfuse Tracing

> **Goal:** Every query that flows through LedgerLens (from the eval harness or the live frontend) is automatically traced with full waterfall visibility — latency, retrieval scores, LLM inputs/outputs, citations, and token usage — without touching a single line of business logic.

---

## What We Instrumented

Three `@observe` decorators were placed at the three critical choke points in the RAG pipeline:

| Span Name | File | What It Captures |
|---|---|---|
| `financial_qa_query` | `app/retrieval/__init__.py` | Full end-to-end latency, user_id, doc_ids, prompt_version, confidence |
| `hybrid_retrieval` | `app/retrieval/__init__.py` | Retrieved chunks, BM25+cross-encoder scores, page numbers |
| `groq_generate_answer` | `app/retrieval/generator.py` | LLM prompt, generated answer, token counts, model name |

---

## Architecture

```
User Query (Frontend or Eval Script)
        │
        ▼
answer_question()  ← @observe (financial_qa_query)
        │
        ├──▶ retrieve()  ← @observe (hybrid_retrieval)
        │         Hybrid Dense + BM25 search
        │         Cross-encoder reranking
        │
        └──▶ generate_answer()  ← @observe (groq_generate_answer)
                  Groq LPU · llama-3.3-70b-versatile
                  <1s generation latency
        │
        ▼
  Langfuse Cloud  ←  Traces flushed automatically
```

---

## Live Trace Evidence

### 1. Traces List — All Incoming Requests

The Langfuse Tracing dashboard showing all captured `financial_qa_query` root traces.
Each row is one user query. Columns show input query and output answer summary in real time.

![Traces List](results/monitor_1.png)

---

### 2. Trace Waterfall — Full Execution Tree

Clicking into a trace reveals the full parent-child waterfall.

![Trace Waterfall](results/monitor_2.png)

**Latency breakdown observed:**

| Span | Latency | % of Total |
|---|---|---|
| `financial_qa_query` (total) | 6.58s | 100% |
| `hybrid_retrieval` | 4.74s | 72% |
| `groq_generate_answer` | 0.93s | 14% |

> **Key insight:** 72% of latency is in retrieval/reranking (CPU-bound cross-encoder), not in the LLM. This immediately tells us where to optimize in production — either cache top-k results or move the cross-encoder to a GPU.

---

### 3. LLM Generation Span Detail

The `groq_generate_answer` span exposes full inputs and outputs to the LLM.

![Groq Generation Detail](results/monitor_3.png)

**Captured automatically:**
- `question` — the exact user query
- `chunks` — the retrieved context sent to the LLM
- `prompt_version` — which prompt template was used (`v1` / `v2`)
- `answer` — the final generated answer
- `confidence` — `HIGH` / `LOW` / `NOT_FOUND`
- `citations` — exact chunk IDs and page numbers cited

---

### 4. Retrieval Span Detail

The `hybrid_retrieval` span exposes what was fetched and scored from ChromaDB.

![Retrieval Span Detail](results/monitor_4.png)

**Captured automatically:**
- Retrieved chunk IDs
- BM25 + cross-encoder blended relevance scores
- Source document and page number per chunk

---

### 5. Timeline View

The Timeline tab shows a Gantt-chart style view of when each span started and ended, making it easy to spot sequential vs. parallel execution.

![Timeline View](results/monitor_5.png)

---

### 6. Additional Dashboard Views

![Monitor View 6](results/monitor_6.png)

![Monitor View 7](results/monitor_7.png)

---

## How to Run the Verification Script

```powershell
backend\.venv\Scripts\python.exe evals\step_7_monitoring\verify_tracing.py
```

**Expected output (with keys set):**
```
=================================================================
  STEP 7: OBSERVABILITY & LANGFUSE TRACING VERIFICATION
=================================================================
✅ Langfuse credentials detected! Tracing is ACTIVE.

Firing test query: What was Tesla's total revenue in Q3 2024?

Completed in 6.56s
Answer: Tesla's total revenue in Q3 2024 was 25,182 million USD.
Confidence: HIGH
Citations: 2 chunks cited

Flushing trace buffer to Langfuse cloud...
✅ Trace uploaded successfully!
👉 Check your dashboard at: https://cloud.langfuse.com
=================================================================
```

---

## Safe Fallback (No Keys)

If `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` are not set in `backend/.env`, the system **does not crash**. All `@observe` decorators fall back to transparent no-op wrappers. The app behaves identically — just without cloud tracing.

---

## What You Can Monitor in Production

| Dimension | Signal |
|---|---|
| **Latency** | P50/P95 per span; retrieval vs. generation breakdown |
| **Refusal Rate** | % of `NOT_FOUND` responses; spike = out-of-scope query surge |
| **Token Usage** | Input (context) vs. output (answer) token ratio per query |
| **Citation Density** | How many of the top-k chunks the LLM actually used |
| **User Feedback** | Thumbs up/down score per trace (Step 8) |
| **Guardrail Hits** | Prompt injection / out-of-scope financial advice (Step 9) |

---

## Key Files

| File | Purpose |
|---|---|
| [`backend/app/observability/tracer.py`](../../backend/app/observability/tracer.py) | Langfuse client init, `@observe` export, safe fallback |
| [`backend/app/retrieval/__init__.py`](../../backend/app/retrieval/__init__.py) | `@observe` on `answer_question()` and `retrieve()` |
| [`backend/app/retrieval/generator.py`](../../backend/app/retrieval/generator.py) | `@observe` on `generate_answer()` |
| [`evals/step_7_monitoring/verify_tracing.py`](verify_tracing.py) | End-to-end verification harness |
