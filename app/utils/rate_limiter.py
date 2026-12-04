import time
import asyncio
from collections import deque

class RateLimiter:
    def __init__(self, max_calls: int = 5, period: float = 60.0):
        """
        Initialize the rate limiter.
        :param max_calls: Maximum allowed calls within the given period.
        :param period: Time window in seconds.
        """
        self.max_calls = max_calls
        self.period = period + 0.1  # Add a small buffer to avoid edge cases
        self.call_times = deque()
        self.lock = asyncio.Lock()

    def _cleanup(self, now: float):
        """
        Remove timestamps that are outside the current rate limit window.
        """
        while self.call_times and now - self.call_times[0] >= self.period:
            self.call_times.popleft()

    def _get_wait_time(self, now: float) -> float:
        """
        Calculate the wait time until the next call is allowed.
        Returns 0 if no wait is needed.
        """
        if len(self.call_times) < self.max_calls:
            return 0.0
        return max(0.0, self.period - (now - self.call_times[0]))

    async def _acquire(self):
        """
        Acquire permission to proceed. Waits if rate limit has been exceeded.
        """
        async with self.lock:
            while True:
                now = time.time()
                self._cleanup(now)

                if len(self.call_times) < self.max_calls:
                    self.call_times.append(now)
                    return

                wait_time = self._get_wait_time(now)
                await asyncio.sleep(wait_time)

    async def __aenter__(self):
        await self._acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass  # No-op for context exit

    def reset(self):
        """
        Reset the call history.
        """
        self.call_times.clear()

    def remaining_calls(self) -> int:
        """
        Return how many calls can still be made in the current window.
        """
        now = time.time()
        self._cleanup(now)
        return max(0, self.max_calls - len(self.call_times))

    def time_until_reset(self) -> float:
        """
        Time until the next call slot becomes available.
        """
        now = time.time()
        self._cleanup(now)
        return self._get_wait_time(now)
