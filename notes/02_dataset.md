# Step 2: Golden Dataset

**Result:** a **100-question** benchmark split into **50 dev** and **50 frozen test** questions. Each category targets a Step 1 failure mode.

**Source:** Tesla Q3 2024 Shareholder Update. All 100 answers were checked by hand against the filing.

## Split

| Set | Size | Use |
|---|:---:|---|
| Dev | 50 | Tuning and debugging |
| Test (frozen) | 50 | Never tuned against. Final, unbiased score |

## Coverage (dev + test)

| Stage | Category | Questions | Targets |
|---|---|:---:|---|
| Retrieval | Table lookup | 20 | Narrative bias |
| Retrieval | Exact acronym (GAAP, EPS, FCF) | 16 | Keyword precision |
| Retrieval | Multi-section | 8 | Cross-page evidence |
| Retrieval | Semantic paraphrase | 6 | Dense search |
| Generation | Numerical precision | 16 | Rounding |
| Generation | Accounting notation, e.g. `(62)` | 16 | Negatives and footnotes |
| Generation | Multi-row arithmetic | 10 | Derived figures |
| Generation | Unanswerable | 8 | Correct refusals |

## Quality Controls
- Every question has an evidence page, a ground-truth answer, `must_include` tokens and `must_not_include` pitfalls such as "14.5 billion".
- Questions were written with GPT-4o and the app runs on Groq, which avoids self-preference bias.

**Links:** [dev set](../evals/step_2_dataset/dev_set.json) · [frozen test set](../evals/step_2_dataset/test_set.json)
