# Step 10: Agent Thinking Test (ACME)

Runs 25 cases on a 10-page multimodal report (tables, a scanned invoice, charts, an image, a form) through the full agent: search, page lookup and calculator.

```mermaid
flowchart LR
    D[25 ACME cases] --> A[Agent<br/>search, page, calculator]
    A --> G1[Retrieval<br/>page hit, MRR]
    A --> G2[Correctness<br/>rules + Gemini judge]
    A --> G3[Faithfulness<br/>Gemini judge]
    A --> T[Tool-call log]
    G1 --> R[runs/*.json]
    G2 --> R
    G3 --> R
    T --> R
```

## Result

| Metric | Baseline (3 cases) | **Final (25 cases)** |
|---|:---:|:---:|
| Retrieval Hit | 100% | **92.0%** |
| Correctness | 0% | **88.0%** |
| Faithfulness | 100%* | **60.0%** |
| Calculator used | 33% | **84.0%** |

\* Inflated by refusals. Full history, fixes and open issues: [CHANGELOG](CHANGELOG.md). Summary: [notes/10](../../notes/10_agent_thinking_test.md).

## Run

From `backend/`:

```powershell
# Smoke test
uv run python ..\evals\step_10_agent_thinking_test\run_evals.py --vlm --ids ACME_002 ACME_003

# Full set (about 30 minutes with the default sleep)
uv run python ..\evals\step_10_agent_thinking_test\run_evals.py --vlm
```

| Flag | Effect |
|---|---|
| `--vlm` | Ingest with vision analysis (needed for charts and invoices) |
| `--reingest` | Delete and re-ingest the PDF first |
| `--ids ACME_001 ...` | Run selected cases |
| `--limit N` | First N cases |
| `--resume` | Skip cases already in `runs/latest_run.json` |
| `--sleep N` | Seconds between cases (default 35, for rate limits) |
| `--prompt-version` | `v1`, `v2` or `v3` (default `v3`) |
| `--top-k` | Chunks passed to the generator |

Needs `GROQ_API_KEY` and `GEMINI_API_KEY` in `backend/.env`.

## Files

| File | Purpose |
|---|---|
| `acme_multimodal_rag_25_evaluation_cases.json` | Cases with expected pages, answers, `must_include` |
| `run_evals.py` | Runner and grader wiring |
| `CHANGELOG.md` | What changed and the measured effect |
| `runs/` | One JSON per run, plus `latest_run.json` |

Errors are saved per case and the run continues, so a rate limit never loses finished work.
