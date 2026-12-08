
class BudgetGuard:
    """Track token consumption and estimated API cost."""

    def __init__(
        self,
        max_tokens: int = 100000,
        max_cost: float = 5.0,
        cost_per_1k_tokens: float = 0.002,
    ):
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")

        if max_cost <= 0:
            raise ValueError("max_cost must be positive")

        if cost_per_1k_tokens < 0:
            raise ValueError("Token cost cannot be negative")

        self.max_tokens = max_tokens
        self.max_cost = max_cost
        self.cost_per_1k_tokens = cost_per_1k_tokens

        self.used_tokens = 0
        self.total_cost = 0.0

    def estimate_cost(self, tokens: int) -> float:
        if tokens < 0:
            raise ValueError("Tokens cannot be negative")

        return (tokens / 1000) * self.cost_per_1k_tokens

    def check(self, tokens: int) -> dict:
        if tokens < 0:
            raise ValueError("Tokens cannot be negative")

        estimated_total_tokens = self.used_tokens + tokens
        estimated_request_cost = self.estimate_cost(tokens)
        estimated_total_cost = self.total_cost + estimated_request_cost

        allowed = (
            estimated_total_tokens <= self.max_tokens
            and estimated_total_cost <= self.max_cost
        )

        return {
            "allowed": allowed,
            "requested_tokens": tokens,
            "used_tokens": self.used_tokens,
            "estimated_total_tokens": estimated_total_tokens,
            "estimated_request_cost": round(estimated_request_cost, 6),
            "estimated_total_cost": round(estimated_total_cost, 6),
            "reason": (
                "Budget available."
                if allowed
                else "Token or cost budget exceeded."
            ),
        }

    def record_usage(self, tokens: int) -> dict:
        result = self.check(tokens)

        if not result["allowed"]:
            raise RuntimeError(result["reason"])

        self.used_tokens += tokens
        self.total_cost += self.estimate_cost(tokens)

        return self.get_usage()

    def get_usage(self) -> dict:
        return {
            "used_tokens": self.used_tokens,
            "max_tokens": self.max_tokens,
            "total_cost": round(self.total_cost, 6),
            "max_cost": self.max_cost,
            "remaining_tokens": self.max_tokens - self.used_tokens,
            "remaining_cost": round(
                max(0, self.max_cost - self.total_cost), 6
            ),
        }

    def reset(self):
        self.used_tokens = 0
        self.total_cost = 0.0
