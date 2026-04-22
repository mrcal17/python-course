from __future__ import annotations

from concurrent.futures import Future
from typing import Any, Callable, Iterable, Iterator


class RateLimitedExecutor:
    """A ThreadPoolExecutor wrapper that rate-limits task starts.

    Construct with a worker pool size and a max-tasks-per-second cap. Tasks
    are executed on the underlying pool, but no more than ``rate_per_second``
    tasks may start in any one-second window. Pass ``float('inf')`` as
    ``rate_per_second`` to disable the cap.

    The public API mirrors ``concurrent.futures.ThreadPoolExecutor``:
    ``submit``, ``map``, ``shutdown``, and context-manager support. Exceptions
    raised by worker functions propagate through ``future.result()`` exactly
    as they do with a plain ``ThreadPoolExecutor``.
    """

    def __init__(self, max_workers: int, rate_per_second: float) -> None:
        raise NotImplementedError

    # ---------- public executor API ----------

    def submit(
        self,
        fn: Callable[..., Any],
        /,
        *args: Any,
        **kwargs: Any,
    ) -> Future:
        """Schedule ``fn(*args, **kwargs)``. Returns a ``Future``.

        Raises ``RuntimeError`` if called after ``shutdown()``.
        """
        raise NotImplementedError

    def map(
        self,
        fn: Callable[..., Any],
        iterable: Iterable[Any],
        *,
        timeout: float | None = None,
    ) -> Iterator[Any]:
        """Parallel map. Results yielded in input order."""
        raise NotImplementedError

    def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
        """Stop accepting new submissions and (optionally) wait for running tasks.

        If ``cancel_futures=True``, any tasks that have not yet started
        executing are cancelled. Calling ``shutdown`` more than once is a no-op.
        """
        raise NotImplementedError

    # ---------- context manager ----------

    def __enter__(self) -> RateLimitedExecutor:
        raise NotImplementedError

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        raise NotImplementedError
