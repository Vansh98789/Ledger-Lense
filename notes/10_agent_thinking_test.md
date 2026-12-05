# Step 10: Agent Thinking Test (ACME Multimodal Evaluation)

**Result:** the agent scored **88% correctness** on 25 multimodal cases, up from 0% at baseline. It uses search, a calculator and a vision model on a 10-page document with tables, charts, images and scans.

## Results

| Metric | Target | Baseline (3 cases) | **Final (25 cases)** | Status |
|---|:---:|:---:|:---:|:---:|
| Retrieval Hit | ≥ 85% | 100% | **92.0%** | ✅ |
| Answer Correctness | ≥ 85% | 0% | **88.0%** | ✅ |
| Answer Faithfulness | ≥ 85% | 100%* | **60.0% (15/25)** | ❌ |
| Calculator Used | — | 33% | **84.0%** | ✅ |

\* Inflated at baseline: refusals ("Not found") pass the grader automatically.
Two cases (ACME_024, ACME_025) failed on Groq rate limits, not on answer quality. On the 23 completed cases, correctness was 95.7% and faithfulness 65.2%.
Faithfulness is below target. Of 8 failures, 6 were correct calculator results the judge could not see in the retrieved chunks, 1 was a wrong judge check, and 1 was a real error (ACME_004, an approximate chart value).

## Correctness by Content Type

| Content type | Pass |
|---|:---:|
| OCR / scanned pages | 3/3 |
| Tables | 2/2 |
| Trends and dates | 5/5 |
| Multi-section synthesis | 3/3 |
| Images and forms | 3/3 |
| Charts | 4/5 |
| Multi-hop and multi-modal reasoning | 2/4 (2 rate-limited) |

## Key Fixes

| Problem | Fix | Effect |
|---|---|---|
| Agent had calculator results but answered "Not found" | Allowed 8 agent steps (was 4), ran pending calculations before answering, added `qa_v3` prompt that treats calculator output as evidence | Calculator use 33% → 84% |
| Values inside scanned pages, charts and images were never indexed | Extract and OCR images and charts on scanned pages, send charts to the VLM (moved to Gemini after the Groq model was decommissioned) | Baseline invoice and chart cases failed; final OCR category 3/3, charts 4/5 |

## Next
- Re-run ACME_024 and ACME_025 once rate limits clear.
- Investigate faithfulness on completed cases (65.2%).

**Links:** [dataset](../evals/step_10_agent_thinking_test/acme_multimodal_rag_25_evaluation_cases.json) · [run script](../evals/step_10_agent_thinking_test/run_evals.py) · [changelog](../evals/step_10_agent_thinking_test/CHANGELOG.md) · [final run](../evals/step_10_agent_thinking_test/runs/run_agent_20261205_125006.json)
