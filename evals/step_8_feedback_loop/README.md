# Step 8: Closed-Loop Feedback

A user's thumbs-down becomes a reviewed regression test. The user's rating is a weak signal; the LLM judge decides whether it is a real failure.

```mermaid
flowchart TD
    U[User clicks thumbs-down] --> API[POST /api/chat/feedback]
    API --> LF[Langfuse trace score = -1]
    LF --> TR[Weekly triage_feedback.py]
    TR --> J{Gemini judge re-grades}
    J -- PASS --> X[False report, dropped]
    J -- FAIL --> C[candidates.json]
    C --> H[Engineer sets promoted = true]
    H --> P[triage_feedback.py --promote]
    P --> D[dev_set.json]
    D --> CI[Next CI run must pass]
```

| Stage | Automated | Human |
|---|:---:|:---:|
| Capture rating | ✅ | |
| Filter false reports | ✅ | |
| Approve and promote | | ✅ |

## Why the judge decides

| Situation | User | Judge score | Action |
|---|:---:|:---:|---|
| Bad answer | -1 | 0.32 | Added to candidates |
| Troll report | -1 | 0.94 | Ignored |
| Good answer | +1 | 0.91 | Nothing stored |

## Run

```powershell
# from backend/
uv run python ..\evals\step_8_feedback_loop\triage_feedback.py            # weekly triage
uv run python ..\evals\step_8_feedback_loop\triage_feedback.py --promote  # after review
```

## API

`POST /api/chat/feedback` (auth required)

```json
{ "trace_id": "456a17f0...", "rating": -1, "comment": "Wrong revenue figure" }
```

Returns `{ "status": "ok", "trace_id": "...", "rating": -1 }`. The `trace_id` comes from the `POST /api/chat/` response.

## Candidate format

```json
{ "trace_id": "456a17f0...", "query": "What was Tesla gross profit in Q3 2024?",
  "answer": "Not found in the document.", "grader_score": 0.32, "user_rating": -1,
  "comment": "It clearly says $3.9B on page 4", "triaged_at": "2026-11-30T05:00:00",
  "promoted": false }
```

## Files

| File | Purpose |
|---|---|
| [`routes/chat.py`](../../backend/app/routes/chat.py) | Feedback endpoint |
| `triage_feedback.py` | Fetch, judge, promote |
| `candidates.json` | Review queue |
