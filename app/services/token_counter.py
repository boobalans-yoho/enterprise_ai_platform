"""Approximate token counting utilities."""

import re
from typing import Any


class TokenCounter:
    """
    Estimate token usage without an external tokenizer.

    This is an approximation, not an exact model tokenizer.
    """

    def __init__(self, chars_per_token: float = 4.0):
        if chars_per_token <= 0:
            raise ValueError("chars_per_token must be positive")

        self.chars_per_token = chars_per_token

    def count_text(self, text: str) -> int:
        """Estimate tokens in a text string."""

        if not text:
            return 0

        # Split words and punctuation into approximate token units.
        pieces = re.findall(r"\w+|[^\w\s]", str(text), flags=re.UNICODE)

        if not pieces:
            return 0

        character_estimate = len(str(text)) / self.chars_per_token

        return max(len(pieces), round(character_estimate))

    def count_messages(self, messages: list[dict]) -> int:
        """Estimate tokens in chat messages."""

        total = 0

        for message in messages:
            total += self.count_text(str(message.get("role", "")))
            total += self.count_text(str(message.get("content", "")))
            total += 4  # Approximate message formatting overhead.

        return total

    def count(self, value: Any) -> int:
        """Count tokens in text or a list of chat messages."""

        if isinstance(value, str):
            return self.count_text(value)

        if isinstance(value, list):
            return self.count_messages(value)

        return self.count_text(str(value))


_default_counter = TokenCounter()


def count_tokens(text: str) -> int:
    """Convenience function for estimating text tokens."""

    return _default_counter.count_text(text)


def estimate_tokens(text: str) -> int:
    """Compatibility alias."""

    return count_tokens(text)