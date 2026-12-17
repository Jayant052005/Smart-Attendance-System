"""Thread-safe in-memory sliding-window rate limiters for auth and QR scan endpoints."""

from collections import defaultdict, deque
import threading
import time

from app.errors import ApiError


class SlidingWindowRateLimiter:
    def __init__(
        self,
        max_attempts: int = 5,
        window_seconds: int = 60,
        error_message: str = "Too many requests. Please wait a minute and try again.",
    ):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.error_message = error_message
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        q = self._attempts[key]
        cutoff = now - self.window_seconds
        while q and q[0] <= cutoff:
            q.popleft()
        return q

    def check(self, key: str, *, max_attempts: int | None = None, window_seconds: int | None = None) -> None:
        limit = self.max_attempts if max_attempts is None else max_attempts
        window = self.window_seconds if window_seconds is None else window_seconds
        now = time.monotonic()
        with self._lock:
            q = self._attempts[key]
            cutoff = now - window
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                raise ApiError(
                    self.error_message,
                    status_code=429,
                    code="TOO_MANY_REQUESTS",
                )

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            q = self._prune(key, now)
            q.append(now)

    def consume(self, key: str, *, max_attempts: int | None = None, window_seconds: int | None = None) -> None:
        limit = self.max_attempts if max_attempts is None else max_attempts
        window = self.window_seconds if window_seconds is None else window_seconds
        now = time.monotonic()
        with self._lock:
            q = self._attempts[key]
            cutoff = now - window
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                raise ApiError(
                    self.error_message,
                    status_code=429,
                    code="TOO_MANY_REQUESTS",
                )
            q.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear_all(self) -> None:
        with self._lock:
            self._attempts.clear()


LoginRateLimiter = SlidingWindowRateLimiter

login_rate_limiter = SlidingWindowRateLimiter(
    max_attempts=5,
    window_seconds=60,
    error_message="Too many login attempts. Please wait a minute and try again.",
)
scan_rate_limiter = SlidingWindowRateLimiter(
    max_attempts=120,
    window_seconds=60,
    error_message="Too many QR scan requests. Please slow down and try again.",
)
scan_failure_rate_limiter = SlidingWindowRateLimiter(
    max_attempts=10,
    window_seconds=60,
    error_message="Too many invalid QR scan attempts. Please wait before scanning again.",
)


def clear_all_rate_limiters() -> None:
    login_rate_limiter.clear_all()
    scan_rate_limiter.clear_all()
    scan_failure_rate_limiter.clear_all()
