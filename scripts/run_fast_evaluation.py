
import json
import sys
import time
import re
from pathlib import Path

# ==================================================
# PROJECT PATHS
# ==================================================

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.rag.pipeline import RAGPipeline

DATASET_PATH = ROOT / "data" / "ragas" / "evaluation_dataset.json"
STORE_PATH = ROOT / "models" / "enterprise_knowledge_store_clean"
REPORT_PATH = ROOT / "reports" / "fast_retrieval_evaluation.json"


# ==================================================
# CUSTOMER ID EXTRACTION
# ==================================================

def extract_customer_id(text):

    match = re.search(
        r"CUST-\d+",
        str(text),
        re.IGNORECASE
    )

    return match.group(0).upper() if match else None


# ==================================================
# EXPECTED SOURCE MAPPING
# CUST-1001 -> customer_case_001.txt
# CUST-1010 -> customer_case_010.txt
# ==================================================

def get_expected_source(customer_id):

    if not customer_id:
        return None

    customer_number = int(
        customer_id.replace("CUST-", "")
    )

    file_number = customer_number - 1000

    if file_number <= 0:
        return None

    return f"customer_case_{file_number:03d}.txt"


# ==================================================
# RECIPROCAL RANK
# ==================================================

def reciprocal_rank(results, expected_customer):

    expected_source = get_expected_source(
        expected_customer
    )

    if not expected_source:
        return 0.0

    for rank, item in enumerate(results, start=1):

        source = str(
            item.get("source", "")
        ).replace("\\", "/")

        if source.lower().endswith(
            expected_source.lower()
        ):
            return 1.0 / rank

    return 0.0


# ==================================================
# MAIN EVALUATION
# ==================================================

def main():

    print("=" * 65)
    print("ENTERPRISE AI CUSTOMER INTELLIGENCE PLATFORM")
    print("FAST RETRIEVAL EVALUATION")
    print("=" * 65)

    # Load evaluation dataset
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with DATASET_PATH.open(
        "r",
        encoding="utf-8"
    ) as file:

        questions = json.load(file)

    total_questions = len(questions)

    answerable_count = sum(
        1 for item in questions
        if item["answerable"]
    )

    unanswerable_count = (
        total_questions - answerable_count
    )

    print("\nTOTAL QUESTIONS:", total_questions)
    print("ANSWERABLE:", answerable_count)
    print("UNANSWERABLE:", unanswerable_count)

    # Load vector store
    print("\nLOADING VECTOR STORE...")

    pipeline = RAGPipeline(
        vector_store_path=str(STORE_PATH)
    )

    stats = pipeline.load()

    print("VECTOR STORE:", stats)

    # Initialize metrics
    hit1 = 0
    hit3 = 0
    hit5 = 0

    total_rr = 0.0
    total_latency = 0.0

    records = []

    # Evaluate questions
    for index, item in enumerate(
        questions,
        start=1
    ):

        question = item["question"]
        ground_truth = item["ground_truth"]
        answerable = item["answerable"]

        start_time = time.perf_counter()

        results = pipeline.search(
            question,
            top_k=5,
            candidate_k=10,
            use_reranker=True
        )

        latency = time.perf_counter() - start_time

        total_latency += latency

        # Extract ID from question first
        expected_customer = (
            extract_customer_id(question)
            or extract_customer_id(ground_truth)
        )

        expected_source = get_expected_source(
            expected_customer
        )

        rr = 0.0

        if answerable:

            rr = reciprocal_rank(
                results,
                expected_customer
            )

            if rr >= 1.0:
                hit1 += 1

            if rr >= (1.0 / 3):
                hit3 += 1

            if rr >= (1.0 / 5):
                hit5 += 1

            total_rr += rr

        top_source = (
            results[0].get("source")
            if results else None
        )

        source_match = rr > 0

        record = {
            "question_number": index,
            "question": question,
            "ground_truth": ground_truth,
            "answerable": answerable,
            "expected_customer": expected_customer,
            "expected_source": expected_source,
            "retrieved_chunks": len(results),
            "reciprocal_rank": round(rr, 4),
            "latency_seconds": round(latency, 4),
            "top_source": top_source,
            "source_match": source_match
        }

        records.append(record)

        print(
            f"[{index}/{total_questions}] "
            f"Latency: {latency:.3f}s | "
            f"RR: {rr:.3f} | "
            f"Expected: {expected_source} | "
            f"Retrieved: {top_source}"
        )

    # Calculate final metrics
    metrics = {

        "total_questions": total_questions,

        "answerable_questions": answerable_count,

        "unanswerable_questions": unanswerable_count,

        "hit_at_1": round(
            hit1 / answerable_count,
            4
        ) if answerable_count else 0,

        "hit_at_3": round(
            hit3 / answerable_count,
            4
        ) if answerable_count else 0,

        "hit_at_5": round(
            hit5 / answerable_count,
            4
        ) if answerable_count else 0,

        "mrr": round(
            total_rr / answerable_count,
            4
        ) if answerable_count else 0,

        "average_latency_seconds": round(
            total_latency / total_questions,
            4
        ) if total_questions else 0
    }

    # Save evaluation report
    report = {

        "evaluation_type": (
            "Customer source retrieval evaluation"
        ),

        "evaluation_method": (
            "Expected customer source filename "
            "matched against retrieved source filenames"
        ),

        "metrics": metrics,

        "results": records
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPORT_PATH.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    # Display final results
    print("\n" + "=" * 65)
    print("FAST RETRIEVAL EVALUATION COMPLETED")
    print("=" * 65)

    print("\nFINAL METRICS")

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\nREPORT SAVED:")
    print(REPORT_PATH)

    print("\nNOTE:")
    print(
        "This evaluation measures customer source retrieval. "
        "It does not measure answer faithfulness or relevance."
    )


if __name__ == "__main__":
    main()
