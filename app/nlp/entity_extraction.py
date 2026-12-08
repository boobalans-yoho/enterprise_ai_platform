import re


def extract_entities(text: str) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text cannot be empty")

    entities = {
        "emails": [],
        "phone_numbers": [],
        "dates": [],
        "money_amounts": [],
        "customer_ids": [],
        "ticket_ids": []
    }

    entities["emails"] = re.findall(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        text
    )

    entities["phone_numbers"] = re.findall(
        r"(?<!\w)(?:\+91[- ]?)?[6-9]\d{9}(?!\w)",
        text
    )

    entities["dates"] = re.findall(
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        text
    )

    entities["money_amounts"] = re.findall(
        r"(?:₹|Rs\.?|INR)\s?[\d,]+(?:\.\d{1,2})?",
        text,
        flags=re.IGNORECASE
    )

    entities["customer_ids"] = re.findall(
        r"\bCUST[-_]?\d+\b",
        text,
        flags=re.IGNORECASE
    )

    entities["ticket_ids"] = re.findall(
        r"\bTICKET[-_]?\d+\b",
        text,
        flags=re.IGNORECASE
    )

    return entities