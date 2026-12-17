"""Keeps one visitor, or a script, from using up the free Groq quota.

Counted in memory, per server process: a restart resets it."""

import time
from collections import deque
from threading import Lock

from .errors import ScreenerError

HOUR = 3600
PER_VISITOR = 10  # clicks that call the model, per browser session and hour
PER_SERVER = 60   # for all visitors together, per hour

_all: deque = deque()
_lock = Lock()


def take(visitor: list, now: float | None = None) -> None:
    """Records one use, or raises if a limit is reached."""
    now = time.monotonic() if now is None else now
    with _lock:
        while _all and now - _all[0] >= HOUR:
            _all.popleft()
        visitor[:] = [t for t in visitor if now - t < HOUR]
        if len(visitor) >= PER_VISITOR or len(_all) >= PER_SERVER:
            raise ScreenerError("Too many checks in the last hour. Please try again later.", status=429)
        _all.append(now)
        visitor.append(now)
