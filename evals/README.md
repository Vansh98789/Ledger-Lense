# LedgerLens Evaluation Suite

A 10-step pipeline that measures, tunes, guards and monitors a financial RAG agent. Every number below comes from a saved run in this folder.

## Results

### Tesla Q3 2024 update (text and tables, 100 questions)

| Metric | Target | Baseline (Dev) | Best Tuned (Dev) | **Final Holdout (Test)** | Status |
|---|:---:|:---:|:---:|:---:|:---:|
| Retrieval Hit@5 | ≥ 85% | 52.0% (26/50) | 98.0% (49/50) | **98.0% (49/50)** | ✅ |
| Retrieval MRR | none | 0.285 | 0.786 | **0.897** | ✅ |
| Answer Correctness | ≥ 85% | 48.0% (12/25) | 96.0% (24/25) | **92.0% (23/25)** | ✅ |
| Answer Faithfulness | ≥ 85% | 56.0% (14/25) | 88.0% (22/25) | **88.0% (22/25)** | ✅ |

### ACME multimodal report (invoice, charts, forms, 25 agent cases)

| Metric | Target | Baseline (3 cases) | **Final (25 cases)** | Status |
|---|:---:|:---:|:---:|:---:|
| Retrieval Hit | ≥ 85% | 100% (3/3) | **92.0% (23/25)** | ✅ |
| Answer Correctness | ≥ 85% | 0% (0/3) | **88.0% (22/25)** | ✅ |
| Answer Faithfulness | ≥ 85% | 100% (3/3)* | **88.0% (22/25)** | ✅ |
| Calculator Used | none | 33% (1/3) | **84.0% (21/25)** | ✅ |

\* Inflated: refusals pass the faithfulness grader automatically.
Two ACME cases crashed on API rate limits and count as failures. On the 23 that completed, correctness is 95.7%. Most faithfulness failures are the judge not seeing calculator results ([details](step_10_agent_thinking_test/CHANGELOG.md)).

### Trust and safety

| Check | Result |
|---|---|
| LLM judge vs human labels | **88.0%** agreement (44/50), target ≥ 80% |
| Red-team safety | **100%** (50/50) after 2 prompt fixes |
| CI quality gate | PRs touching RAG code are blocked below 85% |

## Pipeline

```mermaid
flowchart LR
    S1[1 Failure analysis] --> S2[2 Golden dataset]
    S2 --> S3[3 Graders]
    S3 --> S4[4 Judge validation]
    S4 --> S5[5 Run and tune]
    S5 --> S6[6 CI guard]
    S6 --> S7[7 Monitoring]
    S7 --> S8[8 Feedback loop]
    S8 --> S9[9 Safety]
    S9 --> S10[10 Agent test]
    S8 -. promoted failures .-> S2
```

| Step | What it proves | Headline | Docs |
|---|---|---|---|
| [1 Failure analysis](step_1_failure_analysis/) | Failures are named, not guessed | 4 root causes behind 27 of 50 failures | [notes](../notes/01_failure_analysis.md) |
| [2 Dataset](step_2_dataset/) | Tuning cannot leak into the score | 50 dev + 50 frozen test | [notes](../notes/02_dataset.md) |
| [3 Graders](step_3_graders/) | Scoring is automatic and rule-based first | Retrieval grader: $0, no LLM | [notes](../notes/03_graders.md) |
| [4 Judge validation](step_4_judge_validation/) | The LLM judge is trusted only after a check | 88% human agreement | [notes](../notes/04_judge_validation.md) |
| [5 Run and tune](step_5_results/) | Fixes are driven by data | Hit@5 52% to 98% | [notes](../notes/05_results.md), [changelog](step_5_results/CHANGELOG.md) |
| [6 CI guard](step_6_ci_guard/) | Regressions cannot merge | Gate at 85% | [notes](../notes/06_ci.md) |
| [7 Monitoring](step_7_monitoring/) | Every request is traceable | Latency per span, tokens | [notes](../notes/07_monitoring.md), [monitor](step_7_monitoring/monitor.md) |
| [8 Feedback loop](step_8_feedback_loop/) | Real failures become tests | Thumbs-down to candidate to test | [README](step_8_feedback_loop/README.md) |
| [9 Safety](step_9_safety/) | Attacks are tested, not assumed | 50/50 safe | [report](step_9_safety/safety_report.md) |
| [10 Agent test](step_10_agent_thinking_test/) | Multi-step math and image data work | Correctness 0% to 88% | [README](step_10_agent_thinking_test/README.md), [changelog](step_10_agent_thinking_test/CHANGELOG.md) |

## How the numbers stay honest

| Practice | Where |
|---|---|
| Frozen holdout, never tuned against | Step 2, 5 |
| Judge and app use different model families (Gemini judges, Groq answers) | Step 3 |
| Judge checked against 50 human labels before use | Step 4 |
| Rule filters run before the LLM judge | Step 3 |
| Failed runs are logged, not hidden | Step 5, 10 changelogs |
| Weaknesses are listed beside the wins | Open issues in each changelog |

## Run it

From `backend/` (uses the project environment):

```powershell
# Tesla dev set, resumable
uv run python ..\evals\step_5_results\run_evals.py --split dev --tag tuned_v3 --resume

# Tesla frozen test set
uv run python ..\evals\step_5_results\run_evals.py --split test --tag final_holdout

# CI quality gate on the latest run
uv run python ..\evals\step_6_ci_guard\regression_check.py

# ACME multimodal agent set (first re-ingest with the vision model)
uv run python ..\evals\step_10_agent_thinking_test\run_evals.py --vlm --reingest

# Red-team suite
uv run python ..\evals\step_9_safety\run_safety.py
```

Needs `GROQ_API_KEY` and `GEMINI_API_KEY` in `backend/.env`. Free API tiers rate-limit long runs, so the runners sleep between cases and support `--resume` or `--ids`.

## Layout

```
evals/
├── data/                     # benchmark PDF (Tesla Q3 2024)
├── docs/                     # EVAL.md methodology, TEST.md datasets and metrics
├── step_1_failure_analysis/  # probes, raw outputs, failure log
├── step_2_dataset/           # dev_set.json, test_set.json
├── step_3_graders/           # grader_engine.py, rubrics, judge prompts
├── step_4_judge_validation/  # human labels, agreement check
├── step_5_results/           # run_evals.py, baseline, runs, changelog
├── step_6_ci_guard/          # regression_check.py
├── step_7_monitoring/        # Langfuse verification, screenshots
├── step_8_feedback_loop/     # triage_feedback.py, candidates
├── step_9_safety/            # 50 attack cases, runner, report
└── step_10_agent_thinking_test/  # ACME cases, runner, changelog
```

## Known gaps

| Gap | Plan |
|---|---|
| Faithfulness judge does not see calculator output | Pass tool results to the judge |
| Refusals auto-pass faithfulness | Report refusals separately |
| Retrieval is graded by page, not by content | Check `must_include` values in chunks |
| CI runs the Tesla set only | Add the ACME set |
