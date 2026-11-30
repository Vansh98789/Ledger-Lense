# 07. Production Observability & Tracing (Step 7)

## 1. Executive Summary
- **Objective:** Eliminate the RAG "black box" by establishing live tracing, token accounting, and latency breakdown across the entire pipeline using **Langfuse**.
- **Choke Points Instrumented:**
  1. **Root Trace (`financial_qa_query`):** Measures end-to-end user request latency, session IDs, and tags.
  2. **Retrieval Span (`hybrid_retrieval`):** Captures vector/BM25 candidates, reranker output, and retrieved pages.
  3. **Generation Span (`groq_generate_answer`):** Records input context, prompt version, completion text, and token counts.
- **Fail-Safe Design:** Built with a zero-crash fallback wrapper. If Langfuse keys are absent, tracing calls silently become no-ops.

---

## 2. Observability Architecture

```text
User Question / API Call (/api/chat)
                 │
                 ▼
  [Trace: financial_qa_query] ➔ Logs User ID, Session, Total Latency
                 │
                 ├──► [Span: hybrid_retrieval]
                 │      • ChromaDB Vector Search + BM25
                 │      • Cross-Encoder Reranking
                 │      • Logs: candidate IDs, retrieved page numbers, search latency
                 │
                 └──► [Generation: groq_generate_answer]
                        • Formatted Context & Memory Injection
                        • Groq LLM API Call (openai/gpt-oss-120b)
                        • Logs: Prompt tokens, completion tokens, latency, cost
```

---

## 3. Implementation Details

- **Telemetry Wrapper:** [`backend/app/observability/tracer.py`](file:///c:/Users/Vansh%20Maheshwari/Desktop/leadger_lense/backend/app/observability/tracer.py)
  - Exports safe `@observe` decorator and `langfuse_context`.
- **Instrumentation Sites:**
  - `retrieve()` in [`backend/app/retrieval/__init__.py`](file:///c:/Users/Vansh%20Maheshwari/Desktop/leadger_lense/backend/app/retrieval/__init__.py)
  - `answer_question()` in [`backend/app/retrieval/__init__.py`](file:///c:/Users/Vansh%20Maheshwari/Desktop/leadger_lense/backend/app/retrieval/__init__.py)
  - `generate_answer()` in [`backend/app/retrieval/generator.py`](file:///c:/Users/Vansh%20Maheshwari/Desktop/leadger_lense/backend/app/retrieval/generator.py)
- **Standalone Verification Harness:** [`evals/step_7_monitoring/verify_tracing.py`](file:///c:/Users/Vansh%20Maheshwari/Desktop/leadger_lense/evals/step_7_monitoring/verify_tracing.py)

---

## 4. Verification Command
```powershell
backend\.venv\Scripts\python.exe evals\step_7_monitoring\verify_tracing.py
```
Outputs live latency, retrieved citations, and flushes traces directly to [cloud.langfuse.com](https://cloud.langfuse.com).
