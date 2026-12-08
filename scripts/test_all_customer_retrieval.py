import re
from pathlib import Path

from app.rag.pipeline import RAGPipeline


DATA_DIR = Path("data/knowledge_base")
STORE_PATH = "models/enterprise_knowledge_store_clean"

pipeline = RAGPipeline(vector_store_path=STORE_PATH)

print("RESTORE:", pipeline.load())

passed = 0
failed = []

files = sorted(DATA_DIR.glob("customer_case_*.txt"))

print(f"\nTotal customer files: {len(files)}")
print("\nRUNNING ALL CUSTOMER RETRIEVAL TESTS...\n")

for file_path in files:
    content = file_path.read_text(encoding="utf-8")

    match = re.search(r"CUST-\d+", content, re.IGNORECASE)

    if not match:
        failed.append((file_path.name, "Customer ID missing"))
        continue

    customer_id = match.group(0).upper()

    results = pipeline.search(
        customer_id,
        top_k=5,
        use_reranker=False
    )

    sources = [
        result.get("source", "")
        for result in results
    ]

    if file_path.name in sources:
        passed += 1
        print(f"{customer_id}: PASS")
    else:
        failed.append((customer_id, sources))
        print(f"{customer_id}: FAIL")

print("\n========== FINAL RESULTS ==========")
print(f"Total: {len(files)}")
print(f"Passed: {passed}")
print(f"Failed: {len(failed)}")

if failed:
    print("\nFAILED CASES:")
    for item in failed:
        print(item)

assert len(files) == 60, "Expected exactly 60 customer files"
assert passed == 60, "Some customer retrieval tests failed"

print("\nALL 60 CUSTOMER RETRIEVAL TESTS PASSED")