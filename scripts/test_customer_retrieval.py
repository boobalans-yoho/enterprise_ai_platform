
from app.rag.pipeline import RAGPipeline

pipeline = RAGPipeline(
    vector_store_path="models/enterprise_knowledge_store_clean"
)

print("RESTORE:", pipeline.load())

tests = [
    ("CUST-1001", "customer_case_001.txt"),
    ("CUST-1025", "customer_case_025.txt"),
    ("CUST-1047", "customer_case_047.txt"),
    ("CUST-1060", "customer_case_060.txt"),
]

passed = 0

print("\nCUSTOMER RETRIEVAL TESTS:")

for customer_id, expected_file in tests:
    results = pipeline.search(
        customer_id,
        top_k=5,
        use_reranker=False
    )

    sources = [result.get("source", "") for result in results]

    success = any(
        expected_file in source
        for source in sources
    )

    print(
        customer_id,
        "PASS" if success else "FAIL",
        sources[:3]
    )

    if success:
        passed += 1

print(f"\nPASSED: {passed}/{len(tests)}")

assert passed == len(tests), "Some customer retrieval tests failed"

print("CUSTOMER RETRIEVAL ACCURACY TEST PASSED")
