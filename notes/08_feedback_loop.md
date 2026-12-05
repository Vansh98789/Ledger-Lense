# Step 8: Closed-Loop User Feedback

**Result:** real user complaints become regression tests, and an engineer approves each one.

```text
👎 in chat → POST /api/chat/feedback → Langfuse trace tagged user_feedback = -1
  → weekly triage: Gemini judge re-grades each flagged answer
  → real failures (score < 0.85) saved to candidates.json; false reports dropped
  → engineer review → --promote adds approved cases to dev_set.json
```

| Stage | Automated | Human |
|---|:---:|:---:|
| Capture feedback | ✅ | |
| Filter false reports | ✅ | |
| Approve and promote to the test set | | ✅ |

**Links:** [triage script](../evals/step_8_feedback_loop/triage_feedback.py) · [candidates](../evals/step_8_feedback_loop/candidates.json) · [README](../evals/step_8_feedback_loop/README.md)
