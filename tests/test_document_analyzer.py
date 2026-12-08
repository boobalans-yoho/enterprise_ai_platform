import importlib
import inspect

MODULES = [
    "app.document_analyzer.analyzer",
    "app.document_analyzer.parser",
    "app.document_analyzer.prompts",
    "app.document_analyzer.schemas",
]


def test_document_analyzer_modules_import():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert module is not None


def test_document_analyzer_modules_are_valid():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert inspect.ismodule(module)


def test_document_analyzer_public_members():
    for module_name in MODULES:
        module = importlib.import_module(module_name)

        public_members = [
            name for name, member in inspect.getmembers(module)
            if not name.startswith("_")
        ]

        assert isinstance(public_members, list)

from unittest.mock import Mock, patch
import json
import pytest

from app.document_analyzer import analyzer


def valid_ai_response():
    return {
        "customer": {
            "customer_id": "C101",
            "customer_name": "Arun",
            "age": 30,
            "location": "Chennai",
            "account_status": "active",
            "customer_segment": "premium"
        },
        "ticket": {
            "ticket_id": "T101",
            "category": "billing",
            "priority": "high",
            "status": "open",
            "issue_summary": "Payment issue",
            "resolution": "Pending"
        },
        "total_purchase_value": "INR 1,11,500",
        "strengths": ["Loyal customer"],
        "gaps": [],
        "suitability_score": 85,
        "reasoning": "Good customer"
    }


def mock_response(content):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": content}}]
    }
    return response


def test_analyze_document_empty_text():
    with pytest.raises(ValueError):
        analyzer.analyze_document("  ")


def test_analyze_document_missing_api_key():
    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", ""):
        with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
            analyzer.analyze_document("Customer document")


def test_analyze_document_success():
    content = json.dumps(valid_ai_response())

    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(analyzer.requests, "post", return_value=mock_response(content)):
        result = analyzer.analyze_document("Customer document")

    assert result.customer.customer_name == "Arun"
    assert result.total_purchase_value == 111500.0


def test_analyze_document_markdown_json():
    content = "```json\n" + json.dumps(valid_ai_response()) + "\n```"

    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(analyzer.requests, "post", return_value=mock_response(content)):
        result = analyzer.analyze_document("Customer document")

    assert result.customer.customer_id == "C101"


def test_analyze_document_empty_ai_content():
    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(analyzer.requests, "post", return_value=mock_response("")):
        with pytest.raises(RuntimeError, match="empty response"):
            analyzer.analyze_document("Customer document")


def test_analyze_document_invalid_json():
    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(analyzer.requests, "post", return_value=mock_response("not-json")):
        with pytest.raises(RuntimeError, match="invalid response"):
            analyzer.analyze_document("Customer document")


def test_analyze_document_missing_response_key():
    response = mock_response("{}")

    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(analyzer.requests, "post", return_value=response):
        with pytest.raises(Exception):
            analyzer.analyze_document("Customer document")
def test_analyze_document_timeout():
    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(
             analyzer.requests,
             "post",
             side_effect=analyzer.requests.exceptions.Timeout()
         ):
        with pytest.raises(RuntimeError, match="timed out"):
            analyzer.analyze_document("Customer document")


def test_analyze_document_connection_error():
    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(
             analyzer.requests,
             "post",
             side_effect=analyzer.requests.exceptions.ConnectionError()
         ):
        with pytest.raises(RuntimeError, match="Unable to connect"):
            analyzer.analyze_document("Customer document")


def test_analyze_document_http_error():
    response = Mock()
    response.status_code = 401
    error = analyzer.requests.exceptions.HTTPError(response=response)

    mock = Mock()
    mock.raise_for_status.side_effect = error

    with patch.object(analyzer.settings, "OPENROUTER_API_KEY", "test-key"), \
         patch.object(analyzer.requests, "post", return_value=mock):
        with pytest.raises(RuntimeError, match="HTTP 401"):
            analyzer.analyze_document("Customer document")


def test_normalize_purchase_value_without_value():
    result = analyzer.normalize_purchase_value({})
    assert result == {}


def test_normalize_purchase_value_non_string():
    data = {"total_purchase_value": 1000}
    result = analyzer.normalize_purchase_value(data)
    assert result["total_purchase_value"] == 1000


def test_normalize_purchase_value_invalid_string():
    data = {"total_purchase_value": "INR"}
    result = analyzer.normalize_purchase_value(data)
    assert result["total_purchase_value"] is None


