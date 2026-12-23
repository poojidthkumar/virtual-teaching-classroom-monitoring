"""Slow down password guessing at the login.

Failed logins are counted in memory, which is enough for one server process.
The account is counted as well as the address, because an address can be faked.
"""
import threading
import time
from collections import defaultdict, deque

WINDOW_SECONDS = 15 * 60
MAX_PER_ACCOUNT = 8
MAX_PER_ADDRESS = 40          # a whole class can share one college address
MAX_KEYS = 10_000


class LoginLimit:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._failed: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    @staticmethod
    def _keys(email: str, address: str) -> list[tuple[str, int]]:
        return [(f"account:{email}", MAX_PER_ACCOUNT), (f"address:{address}", MAX_PER_ADDRESS)]

    def wait_seconds(self, email: str, address: str) -> int:
        """0 when a login may be tried, else the seconds to wait."""
        now, wait = self._clock(), 0.0
        with self._lock:
            for key, limit in self._keys(email, address):
                times = self._failed.get(key)
                if times is None:
                    continue
                while times and now - times[0] >= WINDOW_SECONDS:
                    times.popleft()
                if not times:
                    del self._failed[key]
                elif len(times) >= limit:
                    wait = max(wait, WINDOW_SECONDS - (now - times[-limit]))
        return int(wait) + 1 if wait else 0

    def failed(self, email: str, address: str) -> None:
        now = self._clock()
        with self._lock:
            if len(self._failed) >= MAX_KEYS:        # forget old entries, never grow without end
                for key in [k for k, t in self._failed.items() if now - t[-1] >= WINDOW_SECONDS]:
                    del self._failed[key]
                if len(self._failed) >= MAX_KEYS:
                    self._failed.pop(next(iter(self._failed)))
            for key, limit in self._keys(email, address):
                times = self._failed[key]
                times.append(now)
                while len(times) > limit:
                    times.popleft()

    def succeeded(self, email: str) -> None:
        with self._lock:
            self._failed.pop(f"account:{email}", None)

    def reset(self) -> None:
        with self._lock:
            self._failed.clear()


login_limit = LoginLimit()
