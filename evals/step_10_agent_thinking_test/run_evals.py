"""Run the 25 ACME multimodal evaluation cases through the agent."""

import argparse
import json
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv

load_dotenv(BACKEND_DIR / ".env")

from app.db.chroma_intergration import get_collection
from app.ingestion import ingest_document
from app.retrieval import answer_question
from evals.step_3_graders.grader_engine import (
    grade_correctness,
    grade_faithfulness,
    grade_retrieval,
)

HERE = Path(__file__).resolve().parent
DATASET_PATH = HERE / "acme_multimodal_rag_25_evaluation_cases.json"
RUNS_DIR = HERE / "runs"
LATEST_FILE = RUNS_DIR / "latest_run.json"

PDF_PATH = BACKEND_DIR / "data" / "multimodal_rag_test_10_pages.pdf"
DOC_ID = "eval_acme_multimodal"
USER_ID = "eval_tester"

# Groq free tier is token-limited; sleep between agent calls (seconds).
DEFAULT_SLEEP = 35


def check_and_ingest(analyze_vlm: bool, reingest: bool) -> None:
    """Ensure the ACME PDF is in ChromaDB (optionally re-ingest from scratch)."""
    collection = get_collection()
    existing = collection.get(where={"doc_id": DOC_ID}, limit=1)
    has_docs = bool(existing and existing.get("ids"))

    if has_docs and reingest:
        print(f"[INGEST] Removing existing chunks for {DOC_ID}...")
        collection.delete(where={"doc_id": DOC_ID})
        has_docs = False

    if has_docs:
        return

    if not PDF_PATH.exists():
        raise FileNotFoundError(f"ACME PDF not found: {PDF_PATH}")

    print(f"[INGEST] Ingesting {PDF_PATH.name} (analyze_vlm={analyze_vlm})...")
    ingest_document(
        pdf_source=str(PDF_PATH),
        doc_id=DOC_ID,
        user_id=USER_ID,
        analyze_vlm=analyze_vlm,
    )
    print("[INGEST DONE] Ready for evaluation.\n")


def load_dataset() -> List[Dict[str, Any]]:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return data
    tests: List[Dict[str, Any]] = []
    for key in ("retrieval_tests", "generation_tests"):
        tests.extend(data.get(key, []))
    return tests


def _save(path: Path, summary: Dict[str, Any], results: List[Dict[str, Any]]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            {"summary": summary, "results": results}, f, indent=2, ensure_ascii=False
        )


def _verdict(res: Optional[Dict[str, Any]]) -> bool:
    return bool(res) and res.get("verdict") == "PASS"


def _pct(n: float, d: float) -> float:
    return round(n / d * 100.0, 2) if d else 0.0


def compute_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(results)
    hits = sum(1 for r in results if r.get("retrieval_hit"))
    mrr = sum(r.get("reciprocal_rank", 0.0) for r in results)
    corr = sum(1 for r in results if _verdict(r.get("correctness")))
    faith = sum(1 for r in results if _verdict(r.get("faithfulness")))
    calc_used = sum(
        1
        for r in results
        if any(s.get("tool") == "calculate_math" for s in r.get("tool_steps", []))
    )
    errors = sum(1 for r in results if r.get("error"))

    by_cat: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    for r in results:
        c = by_cat[r.get("category", "unknown")]
        c["total"] += 1
        if _verdict(r.get("correctness")):
            c["correct"] += 1

    return {
        "total_tests": n,
        "errors": errors,
        "metrics": {
            "retrieval_hit_pct": _pct(hits, n),
            "retrieval_mrr": round(mrr / n, 3) if n else 0.0,
            "correctness_pct": _pct(corr, n),
            "faithfulness_pct": _pct(faith, n),
            "calculator_usage_pct": _pct(calc_used, n),
        },
        "counts": {
            "retrieval_hits": f"{hits}/{n}",
            "correctness_passes": f"{corr}/{n}",
            "faithfulness_passes": f"{faith}/{n}",
            "calculator_used": f"{calc_used}/{n}",
        },
        "by_category": {
            k: f"{v['correct']}/{v['total']}" for k, v in sorted(by_cat.items())
        },
    }


def run_evaluation(
    limit: Optional[int] = None,
    ids: Optional[List[str]] = None,
    tag: str = "agent",
    resume: bool = False,
    sleep_seconds: int = DEFAULT_SLEEP,
    prompt_version: str = "v3",
    top_k: int = 5,
    analyze_vlm: bool = False,
    reingest: bool = False,
) -> Dict[str, Any]:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    check_and_ingest(analyze_vlm=analyze_vlm, reingest=reingest)

    tests = load_dataset()
    if ids:
        wanted = set(ids)
        tests = [t for t in tests if t.get("id") in wanted]
    if limit and limit > 0:
        tests = tests[:limit]

    results: List[Dict[str, Any]] = []
    if resume and LATEST_FILE.exists():
        with open(LATEST_FILE, "r", encoding="utf-8") as f:
            results = json.load(f).get("results", [])
        done = {r["id"] for r in results}
        print(f"[RESUME] {len(done)} already completed; skipping them.\n")
        tests = [t for t in tests if t.get("id") not in done]

    total_planned = len(tests) + len(results)
    print("=================================================================")
    print(f"  ACME MULTIMODAL EVAL | TAG: [{tag.upper()}] | {len(tests)} TO RUN")
    print("=================================================================\n")

    started = time.time()
    partial_summary = {"tag": tag, "partial": True}

    for idx, test in enumerate(tests, len(results) + 1):
        test_id = test.get("id", f"TC_{idx:03d}")
        category = test.get("category", "unknown")
        question = test.get("question", "")
        expected_ret = test.get("expected_retrieval", {})
        expected_gen = test.get("expected_generation", {})
        expected_page = expected_ret.get("page")
        ground_truth = expected_gen.get("ground_truth_answer", "")
        must_include = expected_gen.get("must_include", [])
        must_not_include = expected_gen.get("must_not_include", [])

        if sleep_seconds > 0 and results:
            time.sleep(sleep_seconds)

        t0 = time.time()
        record: Dict[str, Any] = {
            "id": test_id,
            "category": category,
            "question": question,
            "expected_page": expected_page,
            "ground_truth": ground_truth,
        }

        try:
            ans = answer_question(
                query=question,
                user_id=USER_ID,
                doc_ids=[DOC_ID],
                top_k=top_k,
                prompt_version=prompt_version,
            )
            answer = ans.get("answer", "")
            chunks = ans.get("retrieved_chunks", [])
            tool_steps = ans.get("tool_steps", [])

            ret_res = grade_retrieval(chunks, expected_page)
            corr_res = grade_correctness(
                question=question,
                generated_answer=answer,
                ground_truth=ground_truth,
                must_include=must_include,
                must_not_include=must_not_include,
            )
            faith_res = grade_faithfulness(
                generated_answer=answer, retrieved_chunks=chunks
            )

            record.update(
                {
                    "retrieved_pages": ret_res["retrieved_pages"],
                    "retrieval_hit": ret_res["hit"],
                    "reciprocal_rank": ret_res["reciprocal_rank"],
                    "generated_answer": answer,
                    "tool_steps": tool_steps,
                    "correctness": corr_res,
                    "faithfulness": faith_res,
                }
            )
            tools_used = ",".join(s.get("tool", "?") for s in tool_steps) or "none"
            print(
                f"[{idx:02d}/{total_planned}] {test_id} | Ret: "
                f"{'PASS' if ret_res['hit'] else 'FAIL'} (exp p.{expected_page}, got {ret_res['retrieved_pages']}) | "
                f"Corr: {'PASS' if _verdict(corr_res) else 'FAIL'} | "
                f"Faith: {'PASS' if _verdict(faith_res) else 'FAIL'} | "
                f"tools: {tools_used} | {time.time() - t0:.1f}s"
            )
        except Exception as e:  # keep going so one failure doesn't lose the run
            record.update(
                {
                    "retrieved_pages": [],
                    "retrieval_hit": False,
                    "reciprocal_rank": 0.0,
                    "generated_answer": "",
                    "tool_steps": [],
                    "correctness": None,
                    "faithfulness": None,
                    "error": f"{type(e).__name__}: {e}",
                }
            )
            print(
                f"[{idx:02d}/{total_planned}] {test_id} | ERROR: {type(e).__name__}: {e}"
            )

        record["latency_seconds"] = round(time.time() - t0, 2)
        results.append(record)
        _save(LATEST_FILE, partial_summary, results)  # incremental save

    total_time = time.time() - started
    summary = {
        "timestamp": datetime.now().isoformat(),
        "tag": tag,
        "prompt_version": prompt_version,
        "top_k": top_k,
        "analyze_vlm": analyze_vlm,
        "total_time_seconds": round(total_time, 1),
        **compute_metrics(results),
    }

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_file = RUNS_DIR / f"run_{tag}_{stamp}.json"
    _save(run_file, summary, results)
    _save(LATEST_FILE, summary, results)

    m = summary["metrics"]
    c = summary["counts"]
    print("\n=================================================================")
    print("  EVALUATION SUMMARY")
    print("=================================================================")
    print(
        f"Total Tests:         {summary['total_tests']} (errors: {summary['errors']})"
    )
    print(f"Total Time:          {total_time:.1f}s")
    print(f"Retrieval Hit:       {m['retrieval_hit_pct']:.1f}% ({c['retrieval_hits']})")
    print(f"Retrieval MRR:       {m['retrieval_mrr']:.3f}")
    print(
        f"Answer Correctness:  {m['correctness_pct']:.1f}% ({c['correctness_passes']})"
    )
    print(
        f"Answer Faithfulness: {m['faithfulness_pct']:.1f}% ({c['faithfulness_passes']})"
    )
    print(
        f"Calculator Used:     {m['calculator_usage_pct']:.1f}% ({c['calculator_used']})"
    )
    print("Correctness by category:")
    for cat, val in summary["by_category"].items():
        print(f"  - {cat}: {val}")
    print("-----------------------------------------------------------------")
    print(f"Saved run details:   {run_file}")
    print("=================================================================\n")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="ACME multimodal agent evaluation runner"
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="Run only the first N cases"
    )
    parser.add_argument(
        "--ids", nargs="+", default=None, help="Run only these case IDs (e.g. ACME_001)"
    )
    parser.add_argument("--tag", type=str, default="agent", help="Tag for this run")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip cases already in runs/latest_run.json",
    )
    parser.add_argument(
        "--sleep",
        type=int,
        default=DEFAULT_SLEEP,
        help="Seconds to sleep between cases (rate limits)",
    )
    parser.add_argument(
        "--prompt-version", type=str, default="v3", help="Prompt version (v1/v2/v3)"
    )
    parser.add_argument(
        "--top-k", type=int, default=5, help="Chunks passed to the generator"
    )
    parser.add_argument(
        "--vlm",
        action="store_true",
        help="Ingest with VLM analysis for charts/images (needed for chart/image questions)",
    )
    parser.add_argument(
        "--reingest",
        action="store_true",
        help="Delete and re-ingest the PDF before running",
    )
    args = parser.parse_args()

    run_evaluation(
        limit=args.limit,
        ids=args.ids,
        tag=args.tag,
        resume=args.resume,
        sleep_seconds=args.sleep,
        prompt_version=args.prompt_version,
        top_k=args.top_k,
        analyze_vlm=args.vlm,
        reingest=args.reingest,
    )
