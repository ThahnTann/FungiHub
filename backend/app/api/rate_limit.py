"""Giới hạn tần suất theo địa chỉ IP để chống spam đơn ảo và dò mật khẩu"""
import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.config import get_settings
from app.domain.exceptions import TooManyRequestsError


class RateLimiter:
    """Dùng như một dependency: Depends(RateLimiter(10, 60)) = tối đa 10 lần mỗi 60 giây"""

    def __init__(self, max_calls: int, seconds: int):
        self.max_calls = max_calls
        self.seconds = seconds
        self._calls: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def __call__(self, request: Request) -> None:
        if get_settings().rate_limit_enabled:
            self.hit(request.client.host if request.client else "unknown")

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._calls) > 10_000:  # tránh phình bộ nhớ
                self._calls.clear()
            calls = self._calls[key]
            while calls and calls[0] <= now - self.seconds:
                calls.popleft()
            if len(calls) >= self.max_calls:
                raise TooManyRequestsError("Bạn thao tác hơi nhanh. Chờ một chút rồi thử lại nhé.")
            calls.append(now)


chat_limit = RateLimiter(30, 60)
order_limit = RateLimiter(10, 60)
lookup_limit = RateLimiter(60, 60)
login_limit = RateLimiter(10, 60)
