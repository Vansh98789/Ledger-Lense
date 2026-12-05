r"""
Step 8: Weekly Feedback Triage Script
======================================
Run this once a week to:
  1. Pull all thumbs-down traces from Langfuse
  2. Run our existing Gemini grader on each one
  3. If grader ALSO says it is bad → save to candidates.json for human review
  4. You manually set "promoted": true on real failures
  5. Promoted ones get appended to dev_set.json as new test cases

Usage:
    backend\.venv\Scripts\python.exe evals\step_8_feedback_loop\triage_feedback.py
    backend\.venv\Scripts\python.exe evals\step_8_feedback_loop\triage_feedback.py --promote
"""

import json
import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv

# --- Path setup ---
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))
load_dotenv(REPO_ROOT / "backend" / ".env")

from app.observability.tracer import LANGFUSE_ENABLED

CANDIDATES_FILE = Path(__file__).parent / "candidates.json"
DEV_SET_FILE    = REPO_ROOT / "evals" / "step_2_dataset" / "dev_set.json"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_candidates() -> list:
    if CANDIDATES_FILE.exists():
        return json.loads(CANDIDATES_FILE.read_text())
    return []


def save_candidates(candidates: list) -> None:
    CANDIDATES_FILE.write_text(json.dumps(candidates, indent=2))


def already_in_candidates(trace_id: str, candidates: list) -> bool:
    return any(c["trace_id"] == trace_id for c in candidates)


def run_grader(query: str, answer: str) -> float:
    """
    Re-uses our existing Gemini correctness grader.
    Returns a score between 0.0 and 1.0.
    Falls back to 0.5 if Gemini is unavailable.
    """
    try:
        from evals.step_3_graders.grader_engine import grade_correctness
        result = grade_correctness(query=query, answer=answer, expected_answer=None)
        return result.get("score", 0.5)
    except Exception as exc:
        print(f"  ⚠️  Grader failed ({exc}), defaulting score to 0.5")
        return 0.5


# ---------------------------------------------------------------------------
# Main: Triage
# ---------------------------------------------------------------------------

def triage():
    print("=" * 60)
    print("  STEP 8: WEEKLY FEEDBACK TRIAGE")
    print("=" * 60)

    if not LANGFUSE_ENABLED:
        print("❌ Langfuse not configured. Add keys to backend/.env first.")
        sys.exit(1)

    from langfuse import Langfuse
    client = Langfuse()

    # Fetch traces scored with user_feedback = -1 in the last 7 days
    since = datetime.utcnow() - timedelta(days=7)
    print(f"\nFetching thumbs-down traces since {since.date()} ...")

    # Langfuse v5: iterate observation pages filtered by score
    thumbs_down = []
    try:
        # get traces with negative user feedback score
        page = client.api.score.list(name="user_feedback", value=-1, limit=50)
        scores = page.data if hasattr(page, "data") else []
        print(f"Found {len(scores)} thumbs-down score(s).")
    except Exception as exc:
        print(f"❌ Could not fetch scores from Langfuse: {exc}")
        sys.exit(1)

    candidates = load_candidates()
    new_count = 0

    for score_obj in scores:
        trace_id = score_obj.trace_id
        if already_in_candidates(trace_id, candidates):
            print(f"  ⏭️  Trace {trace_id[:12]}... already in candidates, skipping.")
            continue

        # Fetch the full trace to get query + answer
        try:
            trace = client.api.trace.get(trace_id)
        except Exception:
            print(f"  ⚠️  Could not fetch trace {trace_id[:12]}..., skipping.")
            continue

        # Extract query and answer from trace metadata
        query  = None
        answer = None
        try:
            inp = trace.input or {}
            out = trace.output or {}
            if isinstance(inp, dict):
                query  = inp.get("kwargs", {}).get("query") or inp.get("query")
            if isinstance(out, dict):
                answer = out.get("answer")
        except Exception:
            pass

        if not query or not answer:
            print(f"  ⚠️  Trace {trace_id[:12]}... missing query/answer, skipping.")
            continue

        print(f"\n  Trace: {trace_id[:12]}...")
        print(f"  Query:  {query}")
        print(f"  Answer: {answer[:100]}...")

        # Run grader — only trust the thumbs-down if grader also says FAIL
        grader_score = run_grader(query, answer)
        print(f"  Grader score: {grader_score:.2f} {'❌ BAD' if grader_score < 0.85 else '✅ OK (false report?)'}")

        if grader_score < 0.85:
            candidates.append({
                "trace_id":     trace_id,
                "query":        query,
                "answer":       answer,
                "grader_score": round(grader_score, 3),
                "user_rating":  -1,
                "comment":      score_obj.comment or "",
                "triaged_at":   datetime.utcnow().isoformat(),
                "promoted":     False,   # ← You manually set this to true
            })
            new_count += 1

    save_candidates(candidates)
    print(f"\n✅ Triage complete. {new_count} new candidate(s) added.")
    print(f"📄 Review and approve at: {CANDIDATES_FILE}")
    print("\nSet  'promoted': true  on real failures, then run:")
    print("  python triage_feedback.py --promote")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Main: Promote approved candidates → dev_set.json
# ---------------------------------------------------------------------------

def promote():
    print("=" * 60)
    print("  STEP 8: PROMOTING APPROVED CANDIDATES → DEV SET")
    print("=" * 60)

    candidates = load_candidates()
    to_promote = [c for c in candidates if c.get("promoted") is True]

    if not to_promote:
        print("No candidates marked promoted=true in candidates.json.")
        return

    dev_set = json.loads(DEV_SET_FILE.read_text()) if DEV_SET_FILE.exists() else []
    existing_queries = {q["query"].strip().lower() for q in dev_set}

    added = 0
    for c in to_promote:
        if c["query"].strip().lower() in existing_queries:
            print(f"  ⏭️  Already in dev set: {c['query'][:60]}")
            continue
        dev_set.append({
            "query":         c["query"],
            "expected_page": None,              # Human should fill this later
            "source":        "user_feedback",
            "trace_id":      c["trace_id"],
            "added_at":      datetime.utcnow().isoformat(),
        })
        existing_queries.add(c["query"].strip().lower())
        added += 1
        print(f"  ✅ Added: {c['query'][:70]}")

    DEV_SET_FILE.write_text(json.dumps(dev_set, indent=2))

    # Mark promoted candidates so they aren't re-promoted next week
    for c in candidates:
        if c.get("promoted"):
            c["promoted"] = "done"
    save_candidates(candidates)

    print(f"\n✅ {added} new question(s) added to dev_set.json.")
    print("   Run your eval suite to check if these now pass.")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--promote",
        action="store_true",
        help="Promote approved candidates from candidates.json into dev_set.json",
    )
    args = parser.parse_args()

    if args.promote:
        promote()
    else:
        triage()
