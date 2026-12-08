import pytest

from app.services.retry import retry, retry_call
from app.services.rate_limiter import RateLimiter, RateLimitExceeded
from app.services.token_counter import TokenCounter
from app.services.cost_tracker import CostTracker


def test_token_counter_initialization():
    counter = TokenCounter()
    assert counter is not None


def test_token_counter_counts_text():
    counter = TokenCounter()
    result = counter.count_text("Enterprise AI platform testing")
    assert isinstance(result, int)
    assert result >= 0


def test_token_counter_empty_text():
    counter = TokenCounter()
    result = counter.count_text("")
    assert isinstance(result, int)
    assert result >= 0


def test_token_counter_counts_messages():
    counter = TokenCounter()
    messages = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Welcome"},
    ]
    result = counter.count_messages(messages)
    assert isinstance(result, int)
    assert result >= 0


def test_cost_tracker_initialization():
    tracker = CostTracker()
    assert tracker is not None


def test_cost_tracker_summary():
    tracker = CostTracker()
    summary = tracker.get_summary()
    assert isinstance(summary, dict)


def test_cost_tracker_reset():
    tracker = CostTracker()
    tracker.reset()
    assert isinstance(tracker.get_summary(), dict)


def test_rate_limiter_initialization():
    limiter = RateLimiter()
    assert limiter is not None


def test_rate_limiter_acquire():
    limiter = RateLimiter(max_requests=2, window_seconds=60)
    result = limiter.acquire()
    assert result is not False


def test_rate_limiter_blocks_excess_requests():
    limiter = RateLimiter(max_requests=1, window_seconds=60)
    limiter.acquire()

    with pytest.raises(RateLimitExceeded):
        limiter.acquire(wait=False)


def test_rate_limiter_reset():
    limiter = RateLimiter(max_requests=1, window_seconds=60)
    limiter.acquire()
    limiter.reset()

    result = limiter.acquire()
    assert result is not False


def test_retry_call_success():
    result = retry_call(lambda: "success", max_attempts=2)
    assert result == "success"


def test_retry_call_retries_failure():
    attempts = {"count": 0}

    def unstable_function():
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise ValueError("Temporary failure")
        return "success"

    result = retry_call(
        unstable_function,
        max_attempts=2,
        exceptions=(ValueError,),
    )

    assert result == "success"
    assert attempts["count"] == 2


def test_retry_decorator():
    @retry(max_attempts=2, exceptions=(ValueError,))
    def sample_function():
        return "completed"

    assert sample_function() == "completed"
