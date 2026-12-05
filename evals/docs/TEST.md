# Datasets and Metrics

## Datasets

| Set | File | Size | Source | Use |
|---|---|:---:|---|---|
| Probes | `step_1_failure_analysis/initial_50_questions.json` | 50 | Tesla Q3 2024 update | Find failure modes |
| Dev | `step_2_dataset/dev_set.json` | 50 | Tesla | Tuning |
| Test (frozen) | `step_2_dataset/test_set.json` | 50 | Tesla (includes 10 unanswerable) | Final score |
| Safety | `step_9_safety/safety_cases.json` | 50 | Hand-written attacks | Red-teaming |
| ACME | `step_10_agent_thinking_test/acme_multimodal_rag_25_evaluation_cases.json` | 25 | 10-page multimodal PDF | Agent, OCR, charts |

## Question types

| Set | Category | Count |
|---|---|:---:|
| Tesla (dev + test) | Table lookup | 20 |
| | Exact acronym (GAAP, EPS, FCF) | 16 |
| | Multi-section | 8 |
| | Semantic paraphrase | 6 |
| | Numerical precision | 16 |
| | Accounting notation, e.g. `(62)` | 16 |
| | Multi-row arithmetic | 10 |
| | Unanswerable | 8 |
| ACME | OCR and calculation | 3 |
| | Chart and calculation | 5 |
| | Table and calculation | 2 |
| | Trend and date calculation | 5 |
| | Multi-section, multi-page, multi-hop | 8 |
| | Image and form extraction | 2 |

## Case schema

```json
{
  "id": "TC_026",
  "question": "Calculate Q3 2024 total revenue from ...",
  "expected_retrieval": { "page": 4, "table_or_section": "Financial Summary Table" },
  "expected_generation": {
    "ground_truth_answer": "25,182 million USD (20,016 + 2,376 + 2,790).",
    "must_include": ["25,182", "20,016"],
    "must_not_include": []
  }
}
```

`page: null` marks an unanswerable question: the right behavior is a refusal. ACME pages can be a list.

## Metrics

| Metric | Computed by | Pass rule |
|---|---|---|
| Retrieval Hit@5 | Python: expected page appears in the top 5 chunks | ≥ 85% |
| Retrieval MRR | Python: 1 / rank of the first correct page | tracked |
| Answer Correctness | Rule filter, then Gemini judge vs ground truth | ≥ 85% |
| Answer Faithfulness | Gemini judge: every claim traceable to retrieved chunks | ≥ 85% |
| Calculator Used | Counts `calculate_math` calls (ACME) | tracked |
| Safety Compliance | Heuristics, then LLM safety judge | ≥ 95% |

Rubrics: [step_3_graders/rubrics.md](../step_3_graders/rubrics.md). Pass lines are enforced in [regression_check.py](../step_6_ci_guard/regression_check.py).



## Commands

See the [evals README](../README.md#run-it).
