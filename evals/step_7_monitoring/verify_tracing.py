import sys
import time
from pathlib import Path
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))
load_dotenv(REPO_ROOT / "backend" / ".env")

from app.observability.tracer import LANGFUSE_ENABLED, flush_traces
from app.retrieval import answer_question


def verify_tracing():
    print("=" * 65)
    print("  STEP 7: OBSERVABILITY & LANGFUSE TRACING VERIFICATION")
    print("=" * 65)

    if not LANGFUSE_ENABLED:
        print("⚠️  WARNING: Langfuse keys are NOT set in backend/.env!")
        print("   To send live traces to your dashboard, add:")
        print("     LANGFUSE_PUBLIC_KEY=pk-lf-...")
        print("     LANGFUSE_SECRET_KEY=sk-lf-...")
        print("     LANGFUSE_HOST=https://cloud.langfuse.com")
        print("\nRunning in safe fallback mode (tracing disabled)...\n")
    else:
        print("✅ Langfuse credentials detected! Tracing is ACTIVE.\n")

    test_query = "What was Tesla's total revenue in Q3 2024?"
    print(f"Firing test query: {test_query}")
    t0 = time.time()

    res = answer_question(
        query=test_query,
        user_id="eval_tester",
        doc_ids=["eval_tsla_q3_2024"],
        top_k=5,
        prompt_version="v2",
    )
    elapsed = time.time() - t0

    print(f"\nCompleted in {elapsed:.2f}s")
    print(f"Answer: {res.get('answer')}")
    print(f"Confidence: {res.get('confidence')}")
    print(f"Citations: {len(res.get('citations', []))} chunks cited")

    if LANGFUSE_ENABLED:
        print("\nFlushing trace buffer to Langfuse cloud...")
        flush_traces()
        print("✅ Trace uploaded successfully!")
        print("👉 Check your dashboard at: https://cloud.langfuse.com")
    print("=" * 65)


if __name__ == "__main__":
    verify_tracing()
