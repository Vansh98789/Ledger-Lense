# Step 3: Automated Graders

**Result:** three graders replace manual review. The retrieval grader makes no LLM calls (cost $0, under 1 ms).

| Grader | Method | Catches |
|---|---|---|
| **Retrieval** | Pure Python: Hit@5 and MRR on page numbers | Missed tables and narrative bias |
| **Correctness** | Rule filter (forbidden rounded strings fail instantly), then LLM judge on amounts, currency and direction | Rounding and wrong numbers |
| **Faithfulness** | LLM judge: every claim must come from the retrieved chunks | Hallucination and unjustified refusals |

**Design choice:** the judge is Gemini and the app runs on Groq, so the model never grades its own output.

**Links:** [grader engine](../evals/step_3_graders/grader_engine.py) · [rubrics](../evals/step_3_graders/rubrics.md) · [correctness prompt](../evals/step_3_graders/prompts/correctness.txt) · [faithfulness prompt](../evals/step_3_graders/prompts/faithfulness.txt)
