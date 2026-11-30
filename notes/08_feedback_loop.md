# Step 8: Closed-Loop User Feedback

## Objective
Establish a continuous improvement feedback mechanism that captures negative user signals (👎) and automatically funnels genuine model failures into regression test suites.

## Architecture
1. **Frontend Trigger:** Users submit 👍 or 👎 on specific chat responses in the web interface.
2. **Telemetry Ingestion:** `POST /api/chat/feedback` tags the corresponding Langfuse trace with `user_feedback = -1`.
3. **Weekly Triage (`evals/step_8_feedback_loop/triage_feedback.py`):**
   - Fetches negative feedback traces from Langfuse API.
   - Evaluates queries with the automated Gemini judge (`evals/step_3_graders/grader_engine.py`).
   - Filters out false reports / troll submissions.
   - Appends legitimate model failures (`grader_score < 0.85`) to `candidates.json`.
4. **Human Review Gate:** Engineers inspect `candidates.json`, approve valid edge cases, and run `--promote` to append them into `dev_set.json`.
