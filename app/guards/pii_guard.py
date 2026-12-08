
import re


class PIIGuard:
    """Detect and redact personally identifiable information."""

    PATTERNS = {
        "email": (
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
        ),
        "phone": (
            r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b"
        ),
        "aadhaar": (
            r"\b\d{4}\s?\d{4}\s?\d{4}\b"
        ),
        "pan": (
            r"\b[A-Z]{5}\d{4}[A-Z]\b"
        ),
        "credit_card": (
            r"\b(?:\d[ -]*?){13,19}\b"
        ),
    }

    def __init__(self, replacement: str = "[REDACTED]"):
        self.replacement = replacement

    def detect(self, text: str) -> dict:
        if not isinstance(text, str):
            raise ValueError("Input must be a string")

        findings = []

        for pii_type, pattern in self.PATTERNS.items():
            if re.search(pattern, text, re.IGNORECASE):
                findings.append(pii_type)

        return {
            "contains_pii": bool(findings),
            "pii_types": findings,
        }

    def redact(self, text: str) -> dict:
        detection = self.detect(text)
        redacted_text = text

        for pii_type, pattern in self.PATTERNS.items():
            redacted_text = re.sub(
                pattern,
                self.replacement,
                redacted_text,
                flags=re.IGNORECASE,
            )

        return {
            "contains_pii": detection["contains_pii"],
            "pii_types": detection["pii_types"],
            "original_text": None if detection["contains_pii"] else text,
            "redacted_text": redacted_text,
        }

    def check(self, text: str) -> dict:
        return self.redact(text)


PIIGuard = PIIGuard
