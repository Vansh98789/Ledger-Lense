# Step 8: Closed-Loop User Feedback

> **Goal:** When a real user gets a bad answer, that failure is automatically captured, validated by our LLM judge, and converted into a new test case — so the system gets smarter over time without manual effort per query.

---

## How It Works

```
User clicks 👎 on a bad answer
        ↓
POST /api/chat/feedback  { trace_id, rating: -1, comment }
        ↓
Langfuse trace gets tagged with score = -1
        ↓
Weekly: run triage_feedback.py
        ↓
  Fetches all -1 rated traces from Langfuse (last 7 days)
  Runs Gemini grader on each query+answer
        ├── Grader says PASS → false report, ignored
        └── Grader says FAIL → saved to candidates.json
        ↓
You open candidates.json, set "promoted": true on real failures
        ↓
Run triage_feedback.py --promote
        ↓
Promoted queries added to dev_set.json as new test cases
        ↓
Next CI run → these queries must now pass ≥85% threshold
```

---

## Files

| File | Purpose |
|---|---|
| `backend/app/routes/chat.py` | `POST /api/chat/feedback` endpoint |
| `evals/step_8_feedback_loop/triage_feedback.py` | Weekly triage + promote script |
| `evals/step_8_feedback_loop/candidates.json` | Pool of unreviewed bad queries |

---

## Running It

### Weekly Triage (pulls thumbs-down from Langfuse, filters false reports)
```powershell
backend\.venv\Scripts\python.exe evals\step_8_feedback_loop\triage_feedback.py
```

### After You Review candidates.json (promotes real failures to dev set)
```powershell
backend\.venv\Scripts\python.exe evals\step_8_feedback_loop\triage_feedback.py --promote
```

---

## candidates.json Format

```json
[
  {
    "trace_id":     "456a17f0071f7feb756f8fb1100c4410",
    "query":        "What was Tesla gross profit in Q3 2024?",
    "answer":       "Not found in the document.",
    "grader_score": 0.32,
    "user_rating":  -1,
    "comment":      "It clearly says $3.9B on page 4",
    "triaged_at":   "2026-11-30T05:00:00",
    "promoted":     false    ← set to true to promote this into dev_set.json
  }
]
```

---

## Feedback API

**Endpoint:** `POST /api/chat/feedback`

**Request body:**
```json
{
  "trace_id": "456a17f0071f7feb...",
  "rating": -1,
  "comment": "Wrong revenue figure"
}
```

**Response:**
```json
{ "status": "ok", "trace_id": "456a17f0...", "rating": -1 }
```

> `trace_id` must be passed from the frontend after each chat response. The backend already generates it via Langfuse `@observe`. It needs to be included in the `ChatResponse` schema to wire the frontend thumbs-down button.

---

## Why We Trust Grader > User Alone

| Situation | User rating | Grader score | Action |
|---|---|---|---|
| Genuinely bad answer | -1 | 0.32 | ✅ Added to candidates |
| False report (troll) | -1 | 0.94 | ❌ Ignored |
| Correct answer | +1 | 0.91 | Nothing stored |

The Gemini judge is the **strong label**. The user's thumbs-down is only a **weak signal** that triggers the judge.
