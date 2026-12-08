import pytest

from app.nlp.entity_extraction import extract_entities


def test_extract_entities_empty_text():
    with pytest.raises(ValueError, match="Text cannot be empty"):
        extract_entities("")


def test_extract_entities_whitespace():
    with pytest.raises(ValueError, match="Text cannot be empty"):
        extract_entities("   ")


@pytest.mark.parametrize("value", [None, 123, [], {}])
def test_extract_entities_invalid_input(value):
    with pytest.raises(ValueError, match="Text cannot be empty"):
        extract_entities(value)


def test_extract_all_entity_types():
    text = (
        "Contact test.user@gmail.com, phone +91 9876543210. "
        "Date 04/12/2026. Payment Rs. 1,500.50. "
        "Customer CUST-1234 and ticket TICKET-5678."
    )

    result = extract_entities(text)

    assert result["emails"] == ["test.user@gmail.com"]
    assert result["phone_numbers"] == ["+91 9876543210"]
    assert result["dates"] == ["04/12/2026"]
    assert result["money_amounts"] == ["Rs. 1,500.50"]
    assert result["customer_ids"] == ["CUST-1234"]
    assert result["ticket_ids"] == ["TICKET-5678"]


def test_extract_multiple_entities():
    text = (
        "Emails a@test.com and b@test.org; "
        "phones 9876543210 and 8765432109; "
        "dates 1/2/2025 and 12-11-2026; "
        "customers CUST-1 CUST_2; "
        "tickets TICKET-3 TICKET_4."
    )

    result = extract_entities(text)

    assert len(result["emails"]) == 2
    assert len(result["phone_numbers"]) == 2
    assert len(result["dates"]) == 2
    assert len(result["customer_ids"]) == 2
    assert len(result["ticket_ids"]) == 2


def test_extract_entities_case_insensitive_ids():
    result = extract_entities("cust-123 and ticket-456")

    assert result["customer_ids"] == ["cust-123"]
    assert result["ticket_ids"] == ["ticket-456"]


def test_extract_entities_without_matches():
    result = extract_entities("Hello, welcome to our platform.")

    assert result == {
        "emails": [],
        "phone_numbers": [],
        "dates": [],
        "money_amounts": [],
        "customer_ids": [],
        "ticket_ids": [],
    }


def test_extract_money_formats():
    result = extract_entities(
        "Paid Rs 500, INR 1200 and INR 2,500.75"
    )

    assert result["money_amounts"] == [
        "Rs 500,",
        "INR 1200",
        "INR 2,500.75",
    ]

