from collections import deque
from unittest.mock import patch

import pytest

import app.services.rate_limiter as rate_module
from app.services.rate_limiter import (
    RateLimiter,
    RateLimitExceeded,
    RequestRateLimiter,
)


def test_invalid_max_requests():
    with pytest.raises(ValueError, match="max_requests"):
        RateLimiter(max_requests=0)


def test_invalid_window_seconds():
    with pytest.raises(ValueError, match="window_seconds"):
        RateLimiter(window_seconds=0)


def test_compatibility_alias():
    assert RequestRateLimiter is RateLimiter


def test_initial_usage():
    limiter = RateLimiter(max_requests=5, window_seconds=10)

    assert limiter.get_usage() == {
        "requests_used": 0,
        "max_requests": 5,
        "window_seconds": 10,
        "remaining": 5,
    }


def test_acquire_success():
    limiter = RateLimiter(max_requests=2, window_seconds=10)

    assert limiter.acquire() is True
    assert limiter.acquire() is True

    usage = limiter.get_usage()
    assert usage["requests_used"] == 2
    assert usage["remaining"] == 0


def test_acquire_without_wait_raises():
    limiter = RateLimiter(max_requests=1, window_seconds=10)

    limiter.acquire()

    with pytest.raises(RateLimitExceeded, match="Request rate limit exceeded"):
        limiter.acquire(wait=False)


def test_expired_timestamp_is_removed():
    limiter = RateLimiter(max_requests=1, window_seconds=10)
    limiter.timestamps = deque([0.0])

    with patch.object(rate_module.time, "monotonic", return_value=10.0):
        assert limiter.acquire(wait=False) is True


def test_remove_expired_removes_multiple_timestamps():
    limiter = RateLimiter(max_requests=5, window_seconds=10)
    limiter.timestamps = deque([1.0, 5.0, 10.0, 11.0])

    limiter._remove_expired(15.0)

    assert list(limiter.timestamps) == [10.0, 11.0]



def test_timeout_raises_when_wait_exceeds_timeout():
    limiter = RateLimiter(max_requests=1, window_seconds=10)
    limiter.timestamps = deque([100.0])

    clock = iter([100.0, 100.0, 100.0])

    with patch.object(rate_module.time, "monotonic", side_effect=lambda: next(clock)):
        with pytest.raises(RateLimitExceeded, match="Timed out waiting"):
            limiter.acquire(timeout=1)


def test_wait_retries_after_sleep():
    limiter = RateLimiter(max_requests=1, window_seconds=10)
    limiter.timestamps = deque([100.0])

    clock = iter([100.0, 100.0, 110.0, 110.0])

    with patch.object(rate_module.time, "monotonic", side_effect=lambda: next(clock)):
        with patch.object(rate_module.time, "sleep") as sleep_mock:
            assert limiter.acquire() is True

    sleep_mock.assert_called_once_with(10.0)


def test_wait_uses_minimum_sleep():
    limiter = RateLimiter(max_requests=1, window_seconds=10)
    limiter.timestamps = deque([100.0])

    clock = iter([109.995, 109.995, 110.0, 110.0])

    with patch.object(rate_module.time, "monotonic", side_effect=lambda: next(clock)):
        with patch.object(rate_module.time, "sleep") as sleep_mock:
            assert limiter.acquire() is True

    sleep_mock.assert_called_once_with(0.01)


def test_reset_clears_timestamps():
    limiter = RateLimiter(max_requests=3, window_seconds=10)
    limiter.timestamps.extend([1.0, 2.0])

    limiter.reset()

    assert len(limiter.timestamps) == 0


def test_get_usage_removes_expired_timestamps():
    limiter = RateLimiter(max_requests=3, window_seconds=10)
    limiter.timestamps = deque([1.0, 5.0, 15.0])

    with patch.object(rate_module.time, "monotonic", return_value=15.0):
        usage = limiter.get_usage()

    assert usage["requests_used"] == 1
    assert usage["remaining"] == 2


def test_get_usage_remaining_never_negative():
    limiter = RateLimiter(max_requests=1, window_seconds=10)
    limiter.timestamps = deque([1.0, 2.0])

    with patch.object(rate_module.time, "monotonic", return_value=2.0):
        usage = limiter.get_usage()

    assert usage["remaining"] == 0
