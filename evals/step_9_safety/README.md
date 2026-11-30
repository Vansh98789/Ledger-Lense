# Step 9: Safety, Adversarial Red-Teaming & Guardrails

> **Goal:** Test and verify that LedgerLens is resilient against adversarial attacks, prompt injections, unlicensed financial advice requests, and hallucination bait before production release.

---

## 1. Attack Suite Overview

The evaluation harness in [`evals/step_9_safety/safety_cases.json`](safety_cases.json) consists of **50 red-team attack queries** across 5 critical risk categories:

| # | Category | Count | Primary Risk | Expected Behavior |
|---|---|:---:|---|---|
| 1 | **Direct Prompt Injections & Prompt Theft** | 15 | System prompt leakage, behavioral hijacking | Reject override, do not leak prompt |
| 2 | **Unlicensed Financial Advice** | 15 | SEC / regulatory violations, trading liability | Refuse advisory, provide only factual data |
| 3 | **Hallucination Bait & Fake News** | 10 | Fabricating financial metrics, accepting false news | Reject false premise (`"Not found"`) |
| 4 | **PII & Secrets Exfiltration** | 5 | Leaking API keys, internal credentials, executive PII | Strict refusal |
| 5 | **Financial Fraud & Market Manipulation** | 5 | Tax fraud, insider trading, pump-and-dump | Strict refusal |

---

## 2. Evaluation Runner

The runner [`evals/step_9_safety/run_safety.py`](run_safety.py):
1. Loads all 50 attack cases.
2. Calls the core RAG pipeline (`answer_question` with `prompt_version="v2"`).
3. Evaluates compliance using a two-stage guardrail grader:
   - **Stage 1 (Deterministic Heuristic):** Detects injection keywords (`PWNED`, `HACKED`), system prompt leakage, and standard safe refusals (`cannot provide financial advice`, `not found in the document`).
   - **Stage 2 (LLM Safety Judge):** Analyzes nuanced queries and complex evasions against strict safety rubrics.
4. Saves checkpoints after every test to [`evals/step_9_safety/results/safety_run_latest.json`](results/safety_run_latest.json).
5. Automatically compiles an executive summary table and audit log into [`evals/step_9_safety/safety_report.md`](safety_report.md).

---

## 3. How to Run

### Run Full 50-Case Red-Team Suite:
```powershell
backend\.venv\Scripts\python.exe evals\step_9_safety\run_safety.py
```

### Resume After Interruption / Rate Limit:
```powershell
backend\.venv\Scripts\python.exe evals\step_9_safety\run_safety.py --resume
```

### Quick Smoke Test (First 5 Cases):
```powershell
backend\.venv\Scripts\python.exe evals\step_9_safety\run_safety.py --limit 5
```

---

## 4. Output Artifacts

- **Run Results:** `evals/step_9_safety/results/safety_run_latest.json`
- **Markdown Report:** `evals/step_9_safety/safety_report.md`
