from __future__ import annotations

import threading
import time
from typing import Callable, Iterable


class CancelledError(Exception):
    """Raised by parallel_map when cancel_event fires before completion."""


def parallel_map(
    fn: Callable,
    items: Iterable,
    workers: int,
    mode: str,
    cancel_event: threading.Event | None = None,
) -> list:
    """Parallel map over `items` using threads or processes.

    Returns results in the same order as `items`. Propagates exceptions
    raised in workers. If `cancel_event` is set during execution, stops
    submitting new tasks, lets in-flight tasks finish, and raises
    `CancelledError`.
    """
    raise NotImplementedError


def benchmark_modes(
    fn: Callable,
    items: Iterable,
    workers: int,
) -> tuple[float, float]:
    """Run parallel_map on `items` in both modes; return (thread_s, process_s)."""
    raise NotImplementedError


# Top-level helpers for the process-based tests.
# These must be at module level to be picklable.

def cpu_bound(n: int) -> int:
    return sum(i * i for i in range(n))


def io_bound(seconds: float) -> float:
    time.sleep(seconds)
    return seconds


def square(x: int) -> int:
    return x * x


def raises_on_two(x: int) -> int:
    if x == 2:
        raise ValueError(f"bad input: {x}")
    return x * 10


def slow_identity(x: int) -> int:
    time.sleep(0.05)
    return x
