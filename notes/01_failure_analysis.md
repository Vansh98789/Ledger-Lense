# Step 1: Failure Analysis

**Result:** the baseline failed **27 of 50** probe queries (Hit@5 = **52%**). Four root causes explain all of them.

**Setup:** Tesla Q3 2024 Shareholder Update (31 pages), 50 probe queries.

## Failure Taxonomy

| Failure mode | Layer | Cases | Share |
|---|---|:---:|:---:|
| Narrative text outranks financial tables | Retrieval | 16 | 59% |
| Millions rounded to billions ($2,717M → $2.7B) | Prompt | 5 | 19% |
| False "Not found" with the answer in the top 5 | Prompt | 3 | 11% |
| Table rows split across chunks | Chunking | 3 | 11% |

## Examples

| Query | Expected | System output | Cause |
|---|---|---|---|
| Total assets, Sep 30 2024 | $119,852M (p.27) | "Not found" (p.27 not retrieved) | Narrative bias |
| Income from operations, Q3 | $2,717M | "$2.7 billion" | Rounding |
| Non-GAAP vs GAAP net income gap | $338M | "$0.3 billion" (lost $38M) | Rounding |
| Shanghai Model 3/Y capacity | >950,000/yr (p.7, rank 1) | "Not found" | Refusal despite evidence |

**Links:** [failure log](../evals/step_1_failure_analysis/failure_log.csv) · [probe questions](../evals/step_1_failure_analysis/initial_50_questions.json) · [raw outputs](../evals/step_1_failure_analysis/raw_outputs.json) · [discovery script](../evals/step_1_failure_analysis/run_discovery.py)
