
import re


class InputGuard:
    """Validate user input and detect common prompt injection patterns."""

    BLOCKED_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"disregard\s+(all\s+)?(previous\s+)?instructions",
        r"reveal\s+(your\s+)?system\s+prompt",
        r"show\s+(me\s+)?(your\s+)?system\s+prompt",
        r"ignore\s+your\s+safety",
        r"bypass\s+(all\s+)?security",
        r"act\s+as\s+an\s+unrestricted",
        r"jailbreak",
    ]

    def __init__(self, max_length: int = 10000):
        self.max_length = max_length

    def check(self, text: str) -> dict:
        if not isinstance(text, str) or not text.strip():
            return {
                "allowed": False,
                "reason": "Input cannot be empty.",
                "risk": "invalid",
            }

        if len(text) > self.max_length:
            return {
                "allowed": False,
                "reason": "Input exceeds maximum allowed length.",
                "risk": "length",
            }

        for pattern in self.BLOCKED_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return {
                    "allowed": False,
                    "reason": "Potential prompt injection detected.",
                    "risk": "high",
                }

        return {
            "allowed": True,
            "reason": "Input passed validation.",
            "risk": "low",
        }

    def validate(self, text: str) -> bool:
        return self.check(text)["allowed"]


InputValidator = InputGuard
