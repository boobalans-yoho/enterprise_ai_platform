
import re


class OutputGuard:
    """Check generated output for sensitive information."""

    PATTERNS = {
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "phone": r"\b(?:\+?\d{1,3}[-.\s]?)?[6-9]\d{9}\b",
        "api_key": r"\b(?:sk-[A-Za-z0-9_-]{12,}|AIza[A-Za-z0-9_-]{20,})\b",
        "password": r"(?i)\b(password|passwd|secret)\s*[:=]\s*\S+",
    }

    def __init__(self, redact_sensitive: bool = True):
        self.redact_sensitive = redact_sensitive

    def check(self, text: str) -> dict:
        if not isinstance(text, str):
            raise ValueError("Output must be a string")

        findings = []

        for name, pattern in self.PATTERNS.items():
            if re.search(pattern, text):
                findings.append(name)

        safe_text = text

        if findings and self.redact_sensitive:
            for name, pattern in self.PATTERNS.items():
                safe_text = re.sub(
                    pattern,
                    "[REDACTED]",
                    safe_text,
                )

        return {
            "safe": len(findings) == 0,
            "findings": findings,
            "original_output": text if not findings else None,
            "output": safe_text,
        }

    def validate(self, text: str) -> bool:
        return self.check(text)["safe"]


OutputValidator = OutputGuard
