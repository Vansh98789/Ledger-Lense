# Step 4: Judge Validation

**Result:** the LLM judge agreed with human labels on **44 of 50** outputs (**88%**, target ≥85%).

**Judge:** Google Gemini Flash Lite. **Test set:** 50 real outputs from Step 1.

| Metric | Value |
|---|:---:|
| Agreement with human labels | **88.0% (44/50)** |
| Target | ≥ 85% |
| Status | ✅ Passed |

## What the disagreements showed
- Most recorded disagreements were cases where the judge passed an answer that a human had failed. Examples are a correct-looking figure and an answer that said "Not found".
- One case went the other way. The judge failed an answer that a human had passed.
- The judge reliably penalized rounding ($2.7B vs $2,717M).

**Outcome:** the judge is trusted for the Step 5 benchmark runs. Judge and app use different model families.

**Links:** [human labels](../evals/step_4_judge_validation/human_labels.csv) · [judge comparison results](../evals/step_4_judge_validation/judge_comparison_results.json) · [compare script](../evals/step_4_judge_validation/compare.py)
