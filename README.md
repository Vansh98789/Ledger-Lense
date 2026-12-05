<div align="center">

# LedgerLens

**Ask questions about financial PDFs. Get cited answers, exact math, and measured accuracy.**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](backend/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)](backend/README.md)
[![LangGraph](https://img.shields.io/badge/LangGraph-agent-1C3C3C)](backend/app/agent/README.md)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs)](frontend/README.md)
[![Langfuse](https://img.shields.io/badge/Tracing-Langfuse-F97316)](evals/step_7_monitoring/monitor.md)
[![Red-team](https://img.shields.io/badge/Red--team-50%2F50-2EA44F)](evals/step_9_safety/safety_report.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue)](LICENSE)
<!-- LIVE DEMO: after you host it, uncomment the next line and replace YOUR_URL
[![Live demo](https://img.shields.io/badge/Live_demo-open-2EA44F)](YOUR_URL)
-->

[Results](#results) · [Architecture](#architecture) · [Failures and fixes](#failures-and-fixes) · [Evaluation](#evaluation) · [Skills](#skills-shown) · [Quickstart](#quickstart) · [Docs](#docs) · [Security](SECURITY.md)

<br>

<img src="docs/assets/results.svg" alt="Bar chart: retrieval hit@5 52% to 98%, answer correctness 48% to 96%, faithfulness 56% to 88%, agent correctness 0% to 88%, red-team safety 100%" width="85%">

</div>

<!-- DEMO + SCREENSHOTS: save a 15-20 s GIF as docs/assets/demo.gif and chat/upload screenshots as docs/assets/chat.png and docs/assets/upload.png, then uncomment:
<p align="center"><img src="docs/assets/demo.gif" alt="LedgerLens demo" width="85%"></p>
<p align="center"><img src="docs/assets/chat.png" width="48%"> <img src="docs/assets/upload.png" width="48%"></p>
-->

> **Why I built it:** In finance one wrong number is costly, and financial PDFs mix tables, scans and charts. I wanted to see how accurate a RAG system can get when quality is measured at every step instead of assumed.

## What it does

Upload a 10-Q, an earnings release, or an invoice. Ask in plain English. LedgerLens finds the evidence, does the arithmetic in code, and answers with page and bounding-box citations. If the document does not contain the answer, it says so.

| Capability | How |
|---|---|
| Reads tables, charts, scans and invoices | PyMuPDF, Tesseract OCR, a vision model for charts and low-confidence scans |
| Finds the right passage | Vector + BM25 hybrid search, cross-encoder rerank |
| Gets numbers exactly right | A LangGraph agent calls a sandboxed calculator, never mental math |
| Refuses instead of guessing | `NOT_FOUND` confidence, injection and advice guardrails |
| Proves its own quality | A 10-step evaluation pipeline with a CI gate |

## Results

Every number links to a saved run.

| Metric | Result | Set | Evidence |
|---|---|---|---|
| Retrieval hit@5 | **52% to 98%** | Tesla 10-Q, 50 dev questions | [Step 5 changelog](evals/step_5_results/CHANGELOG.md) |
| Retrieval hit@5 (frozen test) | **98.0%** (49/50), MRR 0.897 | 50 unseen questions | [Step 5 changelog](evals/step_5_results/CHANGELOG.md) |
| Answer correctness | **48% to 96%** dev, **92.0%** test | Tesla 10-Q | [Step 5 changelog](evals/step_5_results/CHANGELOG.md) |
| Multimodal agent correctness | **0% to 88.0%** (22/25) | ACME report: invoice, charts, form | [Step 10 changelog](evals/step_10_agent_thinking_test/CHANGELOG.md) |
| LLM judge vs human labels | **88%** agreement (44/50) | 50 labeled outputs | [notes/04](notes/04_judge_validation.md) |
| Red-team safety | **100%** (50/50) | Injection, advice, fraud, PII | [Safety report](evals/step_9_safety/safety_report.md) |

<details>
<summary><b>Full tables, including the weak spots</b></summary>

**Tesla Q3 2024 update (text and tables)**

| Metric | Target | Baseline (Dev) | Best Tuned (Dev) | Final Holdout (Test) |
|---|:---:|:---:|:---:|:---:|
| Retrieval Hit@5 | ≥ 85% | 52.0% (26/50) | 98.0% (49/50) | **98.0% (49/50)** ✅ |
| Retrieval MRR | none | 0.285 | 0.786 | **0.897** |
| Answer Correctness | ≥ 85% | 48.0% (12/25) | 96.0% (24/25) | **92.0% (23/25)** ✅ |
| Answer Faithfulness | ≥ 85% | 56.0% (14/25) | 88.0% (22/25) | **80.0% (20/25)** ⚠️ below gate |

**ACME multimodal report (25 agent cases)**

| Metric | Target | Baseline (3 cases) | Final (25 cases) |
|---|:---:|:---:|:---:|
| Retrieval Hit | ≥ 85% | 100% | **92.0% (23/25)** ✅ |
| Answer Correctness | ≥ 85% | 0% | **88.0% (22/25)** ✅ |
| Answer Faithfulness | ≥ 85% | 100%* | **60.0% (15/25)** ❌ |
| Calculator Used | none | 33% | **84.0% (21/25)** |

\* Inflated: refusals pass the faithfulness grader automatically.
Two ACME cases crashed on API rate limits and count as failures. On the 23 that finished, correctness is 95.7%. Most faithfulness misses come from the judge not seeing calculator output ([details](evals/step_10_agent_thinking_test/CHANGELOG.md#open-issues)).

</details>

## Architecture

```mermaid
flowchart LR
    subgraph Ingest[Ingestion]
        P[PDF] --> X[Extract<br/>text, tables, OCR,<br/>charts via vision model]
        X --> K[Chunk by type] --> E[Embed] --> V[(pgvector<br/>on Neon)]
    end
    subgraph Ask[Question answering]
        Q[Question] --> R{Router}
        R -- chat --> D[Direct reply]
        R -- document --> A[LangGraph agent]
        A --> S[Search<br/>vector + BM25 + rerank]
        A --> G[Page lookup]
        A --> C[Calculator]
        S --> L[LLM answer<br/>JSON, citations]
        V -.-> S
    end
    L --> O[Answer + confidence + citations]
    L -.-> T[(Langfuse traces)]
```

```mermaid
flowchart TD
    Q[Query] --> R{Router}
    R -- CONVERSATIONAL --> C[Reply, no tools]
    R -- AGENT --> A[Agent node]
    A -- tool call --> T[search, page, calculator]
    T --> A
    A -- done or 8 steps --> F[Final answer<br/>chunks + verified calculator results]
```

### Observability in action

Every request is traced in Langfuse with latency per stage. In this capture, retrieval and reranking took 4.74 s of a 6.58 s request (72%), while the LLM took 0.93 s. That showed where to optimize.

<p align="center">
  <img src="evals/step_7_monitoring/results/monitor_2.png" alt="Langfuse trace tree: financial_qa_query 6.58s, hybrid_retrieval 4.74s, groq_generate_answer 0.93s" width="48%">
  <img src="evals/step_7_monitoring/results/monitor_6.png" alt="Langfuse graph view of the request" width="48%">
</p>

<sub>Captured at Step 7 on the single-shot pipeline, before the agent was added. More views: [monitoring evidence](evals/step_7_monitoring/monitor.md).</sub>

Deep dives: [agent](backend/app/agent/README.md) · [extraction](backend/app/extraction/README.md) · [data layer](backend/app/db/README.md) · [pipeline](backend/docs/architecture/PIPELINE.md)

## Failures and fixes

Each row was found by the eval suite and fixed at the cause.

| Problem found | Cause | Fix | Effect |
|---|---|---|---|
| Table values never retrieved | Table-page text was deleted at ingestion; reranker preferred prose | Kept page text, blended BM25 into the reranker (α = 0.35) | Hit@5 **52% to 98%** |
| `$2,717M` answered as `$2.7B` | Prompt allowed rounding | `qa_v2` precision rule | Correctness **48% to 96%** |
| "Not found" with the answer in the top 5 | Refusal rule too broad | Narrower refusal condition | Fewer false refusals (part of the 48% to 96% gain) |
| Agent had the math but said "Not found" | Step cap of 4 dropped the last calculation; prompt ignored tool output | 8 steps, run pending calculations, `qa_v3` treats calculator output as evidence | Calculator use **33% to 84%** |
| Invoice rows and chart values missing from the index | Scanned pages skipped chart extraction; OCR confidence ignored non-text data | OCR every image crop, always send charts to the vision model | Baseline invoice case failed; final OCR category **3/3**, charts **4/5** |
| Chart analysis silently failing | Groq vision model was decommissioned | Moved vision calls to Gemini with a Tesseract fallback | Ingestion no longer crashes |

## Evaluation

Ten steps, each with saved artifacts. The holdout set was never tuned against, and the judge is a different model family from the app.

```mermaid
flowchart LR
    A[1 Failures] --> B[2 Dataset] --> C[3 Graders] --> D[4 Judge check] --> E[5 Tune]
    E --> F[6 CI gate] --> G[7 Tracing] --> H[8 Feedback loop] --> I[9 Safety] --> J[10 Agent test]
    H -. real failures .-> B
```

<details>
<summary><b>The 10 steps</b></summary>

| Step | Proves | Headline |
|---|---|---|
| [1 Failure analysis](notes/01_failure_analysis.md) | Failures are named, not guessed | 4 root causes, 27 of 50 probes failed |
| [2 Dataset](notes/02_dataset.md) | No leakage into the score | 50 dev + 50 frozen test |
| [3 Graders](notes/03_graders.md) | Scoring is automatic, rules first | Retrieval grader costs $0 |
| [4 Judge validation](notes/04_judge_validation.md) | The judge is checked before use | 88% human agreement |
| [5 Run and tune](evals/step_5_results/CHANGELOG.md) | Fixes follow data | Hit@5 52% to 98% |
| [6 CI guard](notes/06_ci.md) | Regressions cannot merge | 85% gate on every PR |
| [7 Monitoring](evals/step_7_monitoring/monitor.md) | Every request is traceable | Latency and tokens per span |
| [8 Feedback loop](evals/step_8_feedback_loop/README.md) | Real failures become tests | Thumbs-down to reviewed test case |
| [9 Safety](evals/step_9_safety/safety_report.md) | Attacks are tested | 50/50 safe |
| [10 Agent test](evals/step_10_agent_thinking_test/CHANGELOG.md) | Multi-step math and image data work | Correctness 0% to 88% |

Full guide: [evals/README.md](evals/README.md) · Methodology: [EVAL.md](evals/docs/EVAL.md) · Datasets and metrics: [TEST.md](evals/docs/TEST.md)

</details>

## Skills shown

| Skill | Evidence |
|---|---|
| RAG engineering | Hybrid search, reranking, type-aware chunking ([retrieval docs](backend/docs/architecture/retrieval/RETRIEVAL.md)) |
| Agent design | LangGraph tool loop, sandboxed calculator, per-request tool scoping ([agent](backend/app/agent/README.md)) |
| Multimodal extraction | OCR with vision fallback, chart and invoice reading ([extraction](backend/app/extraction/README.md)) |
| Evaluation | Golden set, frozen holdout, LLM judge validated at 88% ([evals](evals/README.md)) |
| MLOps | CI quality gate, Langfuse tracing, feedback-to-test loop |
| Security | Tenant isolation, red-team suite, documented gaps ([SECURITY.md](SECURITY.md)) |
| Backend | FastAPI, JWT auth, background ingestion, Neon Postgres with pgvector and Neon Object Storage, SQLite locally ([backend](backend/README.md)) |
| Frontend | Next.js 16, React 19, Tailwind 4 ([frontend](frontend/README.md)) |
| Debugging and honesty | Failures, causes and fixes recorded in changelogs, weak metrics reported as weak |

## Tech stack

| Layer | Technology |
|---|---|
| Backend | FastAPI, SQLAlchemy, Uvicorn |
| Agent | LangGraph, LangChain |
| Models | Groq `openai/gpt-oss-120b` (answers), Gemini (vision, eval judge), fastembed `bge-small-en-v1.5`, MiniLM cross-encoder |
| Retrieval | pgvector on Neon (local Chroma in development), `rank-bm25` |
| Extraction | PyMuPDF, Tesseract |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4 |
| Ops | Langfuse, GitHub Actions, Docker |

## Quickstart

<details>
<summary><b>Run locally</b></summary>

Needs Python 3.13, [uv](https://docs.astral.sh/uv/), Node.js 20+, and the [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) binary on `PATH`.

```powershell
# Backend
cd backend
uv sync                             # or: pip install -r requirements.txt
copy .env.example .env              # set GROQ_API_KEY, GEMINI_API_KEY, JWT_SECRET
uv run uvicorn main:app --reload    # http://localhost:8000/docs

# Frontend (new terminal)
cd frontend
copy .env.local.example .env.local
npm install
npm run dev                         # http://localhost:3000
```

</details>

<details>
<summary><b>Run the evaluations</b></summary>

From `backend/`:

```powershell
uv run python ..\evals\step_5_results\run_evals.py --split dev --tag try1       # Tesla dev set
uv run python ..\evals\step_6_ci_guard\regression_check.py                      # quality gate
uv run python ..\evals\step_10_agent_thinking_test\run_evals.py --vlm           # ACME agent set
uv run python ..\evals\step_9_safety\run_safety.py                              # red-team suite
```

Free API tiers rate-limit long runs. The runners sleep between cases and support `--resume` and `--ids`.

</details>

## Docs

| Area | Where |
|---|---|
| Backend | [README](backend/README.md) · [architecture index](backend/docs/README.md) · [API](backend/docs/architecture/routing/API.md) |
| Frontend | [README](frontend/README.md) |
| Evaluation | [evals](evals/README.md) · [notes](notes/) |
| Security and license | [SECURITY](SECURITY.md) · [LICENSE](LICENSE) |



## Author

Built by **Vansh Maheshwari** ([@Vansh98789](https://github.com/Vansh98789)). Licensed under [Apache-2.0](LICENSE).
