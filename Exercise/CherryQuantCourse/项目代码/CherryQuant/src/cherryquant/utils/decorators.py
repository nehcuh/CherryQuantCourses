from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable
from functools import wraps



def rate_limit(calls: int, period_s: float) -> Callable:
    """
    Simple in-process rate limiter (sync).

    Args:
        calls: max calls allowed in the window
        period_s: window size in seconds

    Notes:
    - This is a best-effort limiter for a single process, suitable for teaching examples.
    - For distributed / multi-process scheduling, use Redis-based limiter instead.
    """

    if calls <= 0:
        raise ValueError("calls must be positive")
    if period_s <= 0:
        raise ValueError("period_s must be positive")

    timestamps: deque[float] = deque(maxlen=calls)

    def decorator[**P, R](func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            now = time.time()
            if len(timestamps) == calls:
                earliest = timestamps[0]
                elapsed = now - earliest
                if elapsed < period_s:
                    time.sleep(period_s - elapsed)
            timestamps.append(time.time())
            return func(*args, **kwargs)

        return wrapper

    return decorator

