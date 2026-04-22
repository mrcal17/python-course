"""decolib — a small suite of decorators.

Implement the three decorators below. Each must:
  - use functools.wraps on its inner wrapper,
  - preserve the wrapped function's signature (via *args, **kwargs forwarding),
  - return whatever the wrapped function returns on success,
  - stack cleanly with the other two decorators in the module.

See README.md for the full spec and hints.
"""
from __future__ import annotations

import functools
import time
from collections import defaultdict
from typing import Any, Callable


# Public: populated by @timed. Keyed by label (or func.__name__ if no label),
# values are lists of wall-clock durations in seconds, in call order.
stats: dict[str, list[float]] = defaultdict(list)


def timed(label: str | None = None) -> Callable:
    """Record the wall-clock duration of each call.

    Durations (in seconds) are appended to `timed.stats[key]`, where `key`
    is `label` if provided, otherwise the wrapped function's __name__.

    Must be called with parentheses: @timed() or @timed(label="...").
    """
    raise NotImplementedError


def retry(
    max_attempts: int = 3,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    backoff: float = 0,
) -> Callable:
    """Retry the wrapped function on listed exceptions.

    Retries up to `max_attempts` times. If `backoff > 0`, sleeps that many
    seconds between attempts (not after the final attempt). On exhausting
    the attempts, re-raises the last caught exception. Does not catch
    exceptions outside of `exceptions`.
    """
    raise NotImplementedError


def cached_with_expiry(seconds: float) -> Callable:
    """Memoize return values per (args, frozenset(kwargs.items())) with TTL.

    Entries expire `seconds` seconds after insertion. An expired entry is
    recomputed on next access and stored with a fresh timestamp.

    If any argument is unhashable (so the cache key can't be built), raise
    TypeError with a clear message.
    """
    raise NotImplementedError


# Expose `stats` as an attribute of the `timed` decorator function, so users
# can write `timed.stats[...]`. This assignment runs at import time AFTER
# `timed` is defined; leave it in place.
timed.stats = stats  # type: ignore[attr-defined]
