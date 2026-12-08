import pytest

from app.services.cost_tracker import CostTracker, LLMCostTracker


def test_default_initialization():
    tracker = CostTracker()
    summary = tracker.get_summary()

    assert summary["total_requests"] == 0
    assert summary["total_input_tokens"] == 0
    assert summary["total_output_tokens"] == 0
    assert summary["total_tokens"] == 0
    assert summary["total_cost_usd"] == 0.0
    assert summary["models"] == {}


def test_custom_pricing_initialization():
    pricing = {"model-a": {"input": 1.0, "output": 2.0}}
    tracker = CostTracker(pricing)

    assert tracker.pricing["model-a"] == {
        "input": 1.0,
        "output": 2.0,
    }


def test_pricing_input_is_copied():
    pricing = {"model-a": {"input": 1.0, "output": 2.0}}
    tracker = CostTracker(pricing)
    tracker.pricing["model-b"] = {"input": 3.0, "output": 4.0}

    assert "model-b" not in pricing


def test_set_model_pricing():
    tracker = CostTracker()
    tracker.set_model_pricing("model-a", 0.5, 1.5)

    assert tracker.pricing["model-a"] == {
        "input": 0.5,
        "output": 1.5,
    }


@pytest.mark.parametrize(
    "input_price,output_price",
    [(-1, 1), (1, -1), (-1, -1)],
)
def test_negative_model_pricing(input_price, output_price):
    tracker = CostTracker()

    with pytest.raises(ValueError, match="Token prices cannot be negative"):
        tracker.set_model_pricing("model-a", input_price, output_price)


def test_estimate_cost():
    tracker = CostTracker({
        "model-a": {"input": 2.0, "output": 4.0}
    })

    cost = tracker.estimate_cost("model-a", 1_000_000, 500_000)

    assert cost == 4.0


def test_estimate_cost_unknown_model():
    tracker = CostTracker()

    assert tracker.estimate_cost("unknown", 100, 200) == 0.0


def test_record_usage_with_estimated_cost():
    tracker = CostTracker({
        "model-a": {"input": 2.0, "output": 4.0}
    })

    result = tracker.record_usage("model-a", 1000, 500)

    assert result["model"] == "model-a"
    assert result["input_tokens"] == 1000
    assert result["output_tokens"] == 500
    assert result["cost_usd"] == pytest.approx(0.004)


def test_record_usage_with_explicit_cost():
    tracker = CostTracker()

    result = tracker.record_usage(
        "model-a",
        100,
        200,
        cost=0.25,
    )

    assert result["cost_usd"] == 0.25


@pytest.mark.parametrize(
    "input_tokens,output_tokens",
    [(-1, 0), (0, -1), (-1, -1)],
)
def test_negative_token_counts(input_tokens, output_tokens):
    tracker = CostTracker()

    with pytest.raises(ValueError, match="Token counts cannot be negative"):
        tracker.record_usage("model-a", input_tokens, output_tokens)


def test_negative_explicit_cost():
    tracker = CostTracker()

    with pytest.raises(ValueError, match="Cost cannot be negative"):
        tracker.record_usage("model-a", 10, 20, cost=-0.1)


def test_record_multiple_requests_same_model():
    tracker = CostTracker()
    tracker.record_usage("model-a", 100, 50, cost=0.1)
    tracker.record_usage("model-a", 200, 75, cost=0.2)

    summary = tracker.get_summary()
    model = summary["models"]["model-a"]

    assert summary["total_requests"] == 2
    assert summary["total_input_tokens"] == 300
    assert summary["total_output_tokens"] == 125
    assert summary["total_tokens"] == 425
    assert summary["total_cost_usd"] == pytest.approx(0.3)
    assert model["requests"] == 2
    assert model["input_tokens"] == 300
    assert model["output_tokens"] == 125
    assert model["cost"] == pytest.approx(0.3)


def test_record_multiple_models():
    tracker = CostTracker()
    tracker.record_usage("model-a", 100, 50, cost=0.1)
    tracker.record_usage("model-b", 200, 75, cost=0.2)

    summary = tracker.get_summary()

    assert set(summary["models"]) == {"model-a", "model-b"}
    assert summary["models"]["model-a"]["requests"] == 1
    assert summary["models"]["model-b"]["requests"] == 1


def test_get_summary_returns_independent_model_dicts():
    tracker = CostTracker()
    tracker.record_usage("model-a", 10, 20, cost=0.1)

    summary = tracker.get_summary()
    summary["models"]["model-a"]["requests"] = 999

    assert tracker.get_summary()["models"]["model-a"]["requests"] == 1


def test_reset():
    tracker = CostTracker()
    tracker.record_usage("model-a", 100, 50, cost=0.1)

    tracker.reset()
    summary = tracker.get_summary()

    assert summary["total_requests"] == 0
    assert summary["total_input_tokens"] == 0
    assert summary["total_output_tokens"] == 0
    assert summary["total_tokens"] == 0
    assert summary["total_cost_usd"] == 0.0
    assert summary["models"] == {}


def test_reset_empty_tracker():
    tracker = CostTracker()
    tracker.reset()

    assert tracker.get_summary()["total_requests"] == 0


def test_compatibility_alias():
    assert LLMCostTracker is CostTracker
