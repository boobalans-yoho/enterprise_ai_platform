"""Functional tests for Enterprise AI Agent tools."""

from app.agent.tools.crm import update_customer, get_customer
from app.agent.tools.email import draft_email
from app.agent.tools.external_api import fetch_live_data
from app.agent.tools.knowledge import search_knowledge
from app.agent.tools.prediction import predict_churn
from app.agent.tools.sales import query_sales


def test_update_customer():
    customers = {"CUST-1001": {"customer_id": "CUST-1001", "name": "Test Customer", "status": "Active"}}
    result = update_customer("CUST-1001", {"status": "Resolved"}, customers)
    assert result["status"] == "success"
    assert customers["CUST-1001"]["status"] == "Resolved"


def test_get_customer():
    customers = {"CUST-1001": {"customer_id": "CUST-1001", "name": "Test Customer"}}
    result = get_customer("CUST-1001", customers)
    assert result["status"] == "success"
    assert result["customer"]["customer_id"] == "CUST-1001"


def test_get_unknown_customer():
    result = get_customer("UNKNOWN", {})
    assert result["status"] == "not_found"
    assert result["customer_id"] == "UNKNOWN"


def test_draft_email():
    result = draft_email("customer@example.com", "Order Update", "Your order has shipped.")
    assert isinstance(result, dict)


def test_draft_email_contains_recipient():
    result = draft_email("test@example.com", "Test", "Hello")
    assert "test@example.com" in str(result)


def test_draft_email_contains_subject():
    result = draft_email("test@example.com", "Account Update", "Updated")
    assert "Account Update" in str(result)


def test_fetch_live_data():
    def fake_fetcher(endpoint, params=None):
        return {"status": "success", "endpoint": endpoint, "data": [1, 2, 3]}

    result = fetch_live_data("https://example.com/api", fetcher=fake_fetcher)
    assert result["status"] == "success"


def test_fetch_live_data_with_params():
    def fake_fetcher(endpoint, params=None):
        return {"status": "success", "endpoint": endpoint, "data": {"params": params}}

    result = fetch_live_data(
        "https://example.com/api",
        fetcher=fake_fetcher,
        params={"customer_id": "CUST-1001"},
    )
    assert result["status"] == "success"


def test_fetch_live_data_uses_injected_fetcher():
    calls = []

    def fake_fetcher(endpoint, params=None):
        calls.append(endpoint)
        return {"status": "success"}

    fetch_live_data("https://example.com/test", fetcher=fake_fetcher)
    assert len(calls) == 1


def test_search_knowledge():
    result = search_knowledge(
        "delivery delayed",
        [{"content": "Customer delivery was delayed."}],
    )
    assert result["status"] == "success"
    assert len(result["results"]) > 0


def test_search_knowledge_relevant_document():
    result = search_knowledge(
        "delivery delay",
        [{"content": "Delivery delay customer complaint."}],
    )
    assert result["results"][0]["content"] == "Delivery delay customer complaint."


def test_search_knowledge_empty_documents():
    result = search_knowledge("customer issue", [])
    assert result["status"] == "success"
    assert result["results"] == []


def test_prediction():
    class FakeModel:
        def predict(self, features):
            return [1]

    result = predict_churn(FakeModel(), [[10, 20, 30]])
    assert result["status"] == "success"
    assert result["prediction"] == [1]


def test_prediction_result():
    class FakeModel:
        def predict(self, features):
            return [150.5]

    result = predict_churn(FakeModel(), [[1, 2, 3]])
    assert result["prediction"] == [150.5]


def test_prediction_with_probability():
    import numpy as np

    class FakeModel:
        def predict(self, features):
            return np.array([1])

        def predict_proba(self, features):
            return np.array([[0.2, 0.8]])

    result = predict_churn(FakeModel(), [[10, 20]])
    assert result["status"] == "success"
    assert result["probabilities"] == [[0.2, 0.8]]


def test_prediction_without_model_raises_error():
    import pytest

    with pytest.raises(ValueError):
        predict_churn(None, [[1, 2]])


def test_query_sales():
    records = [
        {"region": "North", "month": "November", "sales": 10000},
        {"region": "North", "month": "November", "sales": 15000},
        {"region": "South", "month": "November", "sales": 20000},
    ]
    result = query_sales(records, "North", "November")
    assert result["total_sales"] == 25000


def test_sales_region_filter():
    records = [
        {"region": "North", "month": "November", "sales": 10000},
        {"region": "South", "month": "November", "sales": 20000},
    ]
    result = query_sales(records, "North", "November")
    assert result["total_sales"] == 10000


def test_sales_empty_records():
    result = query_sales([], "North", "November")
    assert result["status"] == "success"
    assert result["total_sales"] == 0
