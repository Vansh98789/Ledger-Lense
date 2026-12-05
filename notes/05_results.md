# Step 5: Run, Diagnose, Tune

**Result:** retrieval rose from **52% to 98%** and correctness from **48% to 96%** on the dev set. All metrics beat the 85% target.

## Dev Set: Baseline vs Tuned

| Metric | Target | Baseline | **Tuned** | Change |
|---|:---:|:---:|:---:|:---:|
| Retrieval Hit@5 | ≥ 85% | 52.0% | **98.0%** | +46.0 pts |
| Retrieval MRR | — | 0.285 | **0.786** | +0.501 |
| Answer Correctness | ≥ 85% | 48.0% | **96.0%** | +48.0 pts |
| Answer Faithfulness | ≥ 85% | 56.0% | **88.0%** | +32.0 pts |

**Frozen test set:** Hit@5 **98.0%**, MRR **0.897**, Correctness **92.0%**, Faithfulness **80.0%**. Faithfulness is the weakest metric.

## Root Causes and Fixes

| Root cause | Fix |
|---|---|
| Table text was deleted at ingestion, so "Total assets" was not searchable | Stopped dropping page text when tables are detected (`extract_data.py`, `clean_data.py`) and re-ingested |
| Reranker preferred prose over table rows | Blended BM25 into the cross-encoder score, `alpha=0.35` (`reranker.py`) |
| Rounding and false refusals | New `qa_v2` prompt: exact millions, narrower refusal rule |

## Before and After

| Case | Baseline | Tuned |
|---|---|---|
| Total assets (p.27) | Wrong pages retrieved | p.27 at rank 2 |
| Free cash flow (6,255 − 3,513) | "$2.7B" | "2,742 million USD" |
| Total deliveries | "Not found" | "462,890 vehicles" |

**Links:** [changelog](../evals/step_5_results/CHANGELOG.md) · [baseline](../evals/step_5_results/baseline.json) · [run script](../evals/step_5_results/run_evals.py) · [all runs](../evals/step_5_results/runs/) · [reranker](../backend/app/retrieval/reranker.py) · [qa_v2 prompt](../backend/app/prompts/v2/qa_v2.txt)
