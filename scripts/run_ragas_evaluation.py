
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.rag.pipeline import RAGPipeline

DATASET_PATH = ROOT / "data" / "ragas" / "evaluation_dataset.json"
STORE_PATH = ROOT / "models" / "enterprise_knowledge_store_clean"
REPORT_PATH = ROOT / "reports" / "fast_retrieval_evaluation.json"


def reciprocal_rank(results, expected):
    for rank, item in enumerate(results, start=1):
        text = item.get("text", "")
        if expected and expected.lower() in text.lower():
            return 1 / rank
    return 0.0


def main():
    with DATASET_PATH.open("r", encoding="utf-8") as f:
        questions = json.load(f)

    pipeline = RAGPipeline(
        vector_store_path=str(STORE_PATH)
    )

    print("LOADING VECTOR STORE...")
    print(pipeline.load())

    records = []
    hit1 = 0
    hit3 = 0
    hit5 = 0
    total_rr = 0
    total_latency = 0
    answerable_count = 0

    for index, item in enumerate(questions, start=1):
        question = item["question"]
        ground_truth = item["ground_truth"]
        answerable = item["answerable"]

        start = time.perf_counter()

        results = pipeline.search(
            question,
            top_k=5,
            candidate_k=10,
            use_reranker=True,
        )

        latency = time.perf_counter() - start
        total_latency += latency

        expected = str(ground_truth).strip()
        rr = reciprocal_rank(results, expected) if answerable else 0.0

        if answerable:
            answerable_count += 1
            if rr >= 1:
                hit1 += 1
            if rr >= 1 / 3:
                hit3 += 1
            if rr >= 1 / 5:
                hit5 += 1
            total_rr += rr

        records.append({
            "question": question,
            "answerable": answerable,
            "retrieved_chunks": len(results),
            "reciprocal_rank": round(rr, 4),
            "latency_seconds": round(latency, 4),
            "top_source": (
                results[0].get("source")
                if results else None
            ),
        })

        print(
            f"[{index}/{len(questions)}] "
            f"Latency: {latency:.3f}s | "
            f"Retrieved: {len(results)}"
        )

    report = {
        "total_questions": len(questions),
        "answerable_questions": answerable_count,
        "unanswerable_questions": len(questions) - answerable_count,
        "hit_at_1": round(hit1 / answerable_count, 4) if answerable_count else 0,
        "hit_at_3": round(hit3 / answerable_count, 4) if answerable_count else 0,
        "hit_at_5": round(hit5 / answerable_count, 4) if answerable_count else 0,
        "mrr": round(total_rr / answerable_count, 4) if answerable_count else 0,
        "average_latency_seconds": round(total_latency / len(questions), 4),
        "results": records,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with REPORT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 50)
    print("FAST RETRIEVAL EVALUATION COMPLETED")
    print("=" * 50)
    print(json.dumps(report, indent=2))
    print("\nREPORT:", REPORT_PATH)


if __name__ == "__main__":
    main()
