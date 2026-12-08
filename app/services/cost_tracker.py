"""Track estimated LLM token usage and API cost."""

import threading
from collections import defaultdict


class CostTracker:
    """
    In-memory LLM usage and cost tracker.

    Prices are USD per 1 million tokens.
    Set the correct model prices before relying on cost estimates.
    """

    DEFAULT_PRICING = {
        # Add or override model pricing when known.
        # "provider/model-name": {
        #     "input": 0.20,
        #     "output": 0.60,
        # },
    }

    def __init__(self, pricing: dict | None = None):
        self.pricing = dict(self.DEFAULT_PRICING)
        if pricing:
            self.pricing.update(pricing)

        self.lock = threading.Lock()
        self.total_requests = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost = 0.0
        self.model_usage = defaultdict(
            lambda: {
                "requests": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "cost": 0.0,
            }
        )

    def set_model_pricing(
        self,
        model: str,
        input_price_per_million: float,
        output_price_per_million: float,
    ) -> None:
        """Configure model prices in USD per million tokens."""

        if input_price_per_million < 0 or output_price_per_million < 0:
            raise ValueError("Token prices cannot be negative")

        self.pricing[model] = {
            "input": input_price_per_million,
            "output": output_price_per_million,
        }

    def estimate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Estimate request cost in USD."""

        rates = self.pricing.get(model)

        if rates is None:
            return 0.0

        input_cost = (
            input_tokens * rates["input"] / 1_000_000
        )
        output_cost = (
            output_tokens * rates["output"] / 1_000_000
        )

        return input_cost + output_cost

    def record_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost: float | None = None,
    ) -> dict:
        """Record usage from one LLM request."""

        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("Token counts cannot be negative")

        if cost is None:
            cost = self.estimate_cost(
                model, input_tokens, output_tokens
            )

        if cost < 0:
            raise ValueError("Cost cannot be negative")

        with self.lock:
            self.total_requests += 1
            self.total_input_tokens += input_tokens
            self.total_output_tokens += output_tokens
            self.total_cost += cost

            usage = self.model_usage[model]
            usage["requests"] += 1
            usage["input_tokens"] += input_tokens
            usage["output_tokens"] += output_tokens
            usage["cost"] += cost

        return {
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": round(cost, 8),
        }

    def get_summary(self) -> dict:
        """Return total usage and per-model usage."""

        with self.lock:
            return {
                "total_requests": self.total_requests,
                "total_input_tokens": self.total_input_tokens,
                "total_output_tokens": self.total_output_tokens,
                "total_tokens": (
                    self.total_input_tokens
                    + self.total_output_tokens
                ),
                "total_cost_usd": round(self.total_cost, 8),
                "models": {
                    model: dict(values)
                    for model, values in self.model_usage.items()
                },
            }

    def reset(self) -> None:
        """Reset recorded usage."""

        with self.lock:
            self.total_requests = 0
            self.total_input_tokens = 0
            self.total_output_tokens = 0
            self.total_cost = 0.0
            self.model_usage.clear()


# Compatibility alias
LLMCostTracker = CostTracker