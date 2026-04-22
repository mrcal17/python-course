from __future__ import annotations

import asyncio
import threading
from typing import Any, Callable, Coroutine


class AsyncBridge:
    """Expose a sync API backed by a background-thread event loop.

    Construct with no arguments. The constructor starts a daemon thread
    running its own event loop via ``loop.run_forever()`` and returns
    only after the loop is confirmed to be accepting work.

    ``bridge.run(coro)`` submits a coroutine to the background loop and
    blocks on the result, propagating exceptions. Safe to call from any
    thread, including concurrently from multiple threads.

    ``bridge.close()`` stops the loop cleanly and joins the thread.
    Idempotent — calling it more than once is a no-op.

    Usable as a context manager::

        with AsyncBridge() as b:
            result = b.run(some_coro())
    """

    def __init__(self) -> None:
        raise NotImplementedError

    def run(self, coro: Coroutine[Any, Any, Any]) -> Any:
        """Submit ``coro`` to the background loop and block on the result.

        Exceptions raised inside ``coro`` propagate to the caller.
        """
        raise NotImplementedError

    def close(self) -> None:
        """Stop the loop cleanly and join the background thread. Idempotent."""
        raise NotImplementedError

    def __enter__(self) -> "AsyncBridge":
        raise NotImplementedError

    def __exit__(self, exc_type, exc, tb) -> None:
        raise NotImplementedError


async def await_blocking(fn: Callable[..., Any], *args: Any, timeout: float | None = None) -> Any:
    """Async wrapper around a blocking call, via ``asyncio.to_thread``.

    If ``timeout`` is not ``None``, raises ``asyncio.TimeoutError`` if the
    wrapped call does not complete in time. Note: Python threads cannot be
    cancelled, so the underlying thread may continue running after a
    timeout; its result is discarded.
    """
    raise NotImplementedError
