import pytest

from app.agent.tools.crm import update_customer, get_customer
from app.agent.tools.email import draft_email
from app.agent.tools.external_api import fetch_live_data
from app.agent.tools.knowledge import search_knowledge
from app.agent.tools.prediction import predict_churn
from app.agent.tools.sales import query_sales


# CRM TESTS

def test_crm_rejects_empty_customer_id():
    with pytest.raises(ValueError, match="Customer ID"):
        update_customer("", {"name": "Test"}, {})


def test_crm_rejects_invalid_updates():
    with pytest.raises(ValueError, match="Updates"):
        update_customer("C1", [], {"C1": {}})


def test_crm_rejects_empty_updates():
    with pytest.raises(ValueError, match="Updates"):
        update_customer("C1", {}, {"C1": {}})


def test_crm_rejects_invalid_customer_store():
    with pytest.raises(ValueError, match="Customers"):
        update_customer("C1", {"name": "Test"}, [])


def test_crm_customer_not_found():
    result = update_customer("missing", {"name": "Test"}, {})
    assert result["status"] == "not_found"


def test_crm_get_customer_not_found():
    result = get_customer("missing", {})
    assert result["status"] == "not_found"


def test_crm_update_customer_success():
    customers = {"C1": {"name": "Old"}}
    result = update_customer("C1", {"name": "New"}, customers)

    assert result["status"] == "success"
    assert result["customer"]["name"] == "New"
    assert result["updated_fields"] == ["name"]


def test_crm_get_customer_success_returns_copy():
    customers = {"C1": {"name": "Test"}}
    result = get_customer("C1", customers)

    result["customer"]["name"] = "Changed"
    assert customers["C1"]["name"] == "Test"


# EMAIL TESTS

def test_email_rejects_invalid_recipient():
    with pytest.raises(ValueError, match="recipient"):
        draft_email("invalid", "Subject", "Message")


def test_email_rejects_empty_subject():
    with pytest.raises(ValueError, match="subject"):
        draft_email("test@example.com", " ", "Message")


def test_email_rejects_empty_message():
    with pytest.raises(ValueError, match="message"):
        draft_email("test@example.com", "Subject", " ")


def test_email_draft_success():
    result = draft_email(
        "test@example.com",
        "Test subject",
        "Test message",
    )
    assert result["status"] == "draft_created"
    assert result["sent"] is False


# EXTERNAL API TESTS

def test_external_api_rejects_empty_endpoint():
    with pytest.raises(ValueError, match="endpoint"):
        fetch_live_data("", lambda endpoint, params: {})


def test_external_api_rejects_non_string_endpoint():
    with pytest.raises(ValueError, match="endpoint"):
        fetch_live_data(None, lambda endpoint, params: {})


def test_external_api_rejects_invalid_fetcher():
    with pytest.raises(ValueError, match="fetcher"):
        fetch_live_data("/api", "not callable")


def test_external_api_handles_fetcher_exception():
    def failing_fetcher(endpoint, params=None):
        raise RuntimeError("API unavailable")

    result = fetch_live_data("/api", failing_fetcher)

    assert result["status"] == "error"
    assert result["error"] == "API unavailable"


def test_external_api_success():
    result = fetch_live_data(
        "/api",
        lambda endpoint, params: {"value": 123},
    )
    assert result["status"] == "success"
    assert result["data"] == {"value": 123}


# KNOWLEDGE SEARCH TESTS

def test_knowledge_rejects_empty_query():
    with pytest.raises(ValueError, match="query"):
        search_knowledge(" ", [])


def test_knowledge_rejects_invalid_documents():
    with pytest.raises(ValueError, match="Documents"):
        search_knowledge("AI", {})


def test_knowledge_rejects_invalid_top_k():
    with pytest.raises(ValueError, match="top_k"):
        search_knowledge("AI", [], top_k=0)


def test_knowledge_skips_unsupported_document_types():
    result = search_knowledge(
        "python",
        [123, None, "Python is useful"],
    )
    assert result["total_matches"] == 1


def test_knowledge_skips_empty_documents():
    result = search_knowledge(
        "python",
        ["", "   ", {"content": "  "}],
    )
    assert result["total_matches"] == 0


def test_knowledge_searches_dictionary_documents():
    result = search_knowledge(
        "python",
        [
            {
                "content": "Python backend development",
                "metadata": {"source": "guide"},
            }
        ],
    )
    assert result["total_matches"] == 1
    assert result["results"][0]["metadata"]["source"] == "guide"


def test_knowledge_returns_no_match():
    result = search_knowledge("database", ["Python programming"])
    assert result["total_matches"] == 0


# PREDICTION TESTS

def test_prediction_rejects_missing_model():
    with pytest.raises(ValueError, match="trained prediction model"):
        predict_churn(None, [[1, 2]])


def test_prediction_rejects_model_without_predict():
    with pytest.raises(ValueError, match="predict method"):
        predict_churn(object(), [[1, 2]])


def test_prediction_handles_model_exception():
    class BrokenModel:
        def predict(self, features):
            raise RuntimeError("Prediction failed")

    result = predict_churn(BrokenModel(), [[1, 2]])

    assert result["status"] == "error"
    assert result["error"] == "Prediction failed"


def test_prediction_success_with_probability():
    class Model:
        def predict(self, features):
            return [1]

        def predict_proba(self, features):
            import numpy as np
            return np.array([[0.2, 0.8]])

    result = predict_churn(Model(), [[1, 2]])

    assert result["status"] == "success"
    assert result["prediction"] == [1]
    assert result["probabilities"] == [[0.2, 0.8]]


# SALES TESTS

def test_sales_rejects_invalid_records():
    with pytest.raises(ValueError, match="Sales records"):
        query_sales({})


def test_sales_skips_non_dictionary_records():
    result = query_sales(
        ["invalid", None, {"region": "North", "month": "January", "sales": 100}]
    )
    assert result["records_found"] == 1


def test_sales_filters_by_region():
    result = query_sales(
        [
            {"region": "North", "month": "January", "sales": 100},
            {"region": "South", "month": "January", "sales": 200},
        ],
        region="North",
    )
    assert result["total_sales"] == 100


def test_sales_filters_by_month():
    result = query_sales(
        [
            {"region": "North", "month": "January", "sales": 100},
            {"region": "North", "month": "February", "sales": 200},
        ],
        month="February",
    )
    assert result["total_sales"] == 200


def test_sales_skips_invalid_sales_values():
    result = query_sales(
        [
            {"region": "North", "sales": "invalid"},
            {"region": "North", "sales": 50},
            {"region": "North", "sales": None},
        ]
    )
    assert result["total_sales"] == 50

