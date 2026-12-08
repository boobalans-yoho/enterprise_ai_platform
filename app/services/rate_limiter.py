"""Thread-safe in-memory request rate limiter."""

import time
import threading
from collections import deque


class RateLimitExceeded(Exception):
    """Raised when the request limit is exceeded."""


class RateLimiter:
    """
    Sliding-window rate limiter.

    Example:
        limiter = RateLimiter(max_requests=10, window_seconds=60)
        limiter.acquire()
    """

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        if max_requests < 1:
            raise ValueError("max_requests must be at least 1")

        if window_seconds < 1:
            raise ValueError("window_seconds must be at least 1")

        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.timestamps = deque()
        self.lock = threading.Lock()

    def _remove_expired(self, now: float) -> None:
        cutoff = now - self.window_seconds

        while self.timestamps and self.timestamps[0] <= cutoff:
            self.timestamps.popleft()

    def acquire(
        self,
        wait: bool = True,
        timeout: float | None = None,
    ) -> bool:
        """Acquire permission to make one request."""

        started = time.monotonic()

        while True:
            with self.lock:
                now = time.monotonic()
                self._remove_expired(now)

                if len(self.timestamps) < self.max_requests:
                    self.timestamps.append(now)
                    return True

                wait_time = (
                    self.timestamps[0]
                    + self.window_seconds
                    - now
                )

            if not wait:
                raise RateLimitExceeded("Request rate limit exceeded")

            if timeout is not None:
                elapsed = time.monotonic() - started

                if elapsed + wait_time > timeout:
                    raise RateLimitExceeded(
                        "Timed out waiting for rate limit"
                    )

            time.sleep(max(wait_time, 0.01))

    def reset(self) -> None:
        """Clear all recorded request timestamps."""

        with self.lock:
            self.timestamps.clear()

    def get_usage(self) -> dict:
        """Return current request usage."""

        with self.lock:
            self._remove_expired(time.monotonic())

            return {
                "requests_used": len(self.timestamps),
                "max_requests": self.max_requests,
                "window_seconds": self.window_seconds,
                "remaining": max(
                    self.max_requests - len(self.timestamps), 0
                ),
            }


# Compatibility alias
RequestRateLimiter = RateLimiter