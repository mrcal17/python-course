# Module 28 Capstone: AsyncBridge

## Goal

Build `AsyncBridge` — a utility class that lets sync code run coroutines on a persistent background event loop. This is the pattern behind any "sync facade on an async library": one thread owns a long-lived event loop, and sync callers submit coroutines to it via `run_coroutine_threadsafe`.

By the end, this should work:

```python
import asyncio

async def fetch(x):
    await asyncio.sleep(0.01)
    return x * 2

with AsyncBridge() as b:
    print(b.run(fetch(21)))   # 42
```

## Why it matters

Three realistic situations need exactly this pattern:

1. You have an async-internal library and most of your users are sync.
2. You are inside a sync framework (a CLI tool, a legacy web handler, a test runner) that cannot go async without a rewrite — but you need to call an async SDK.
3. You have a test that calls an async function dozens of times; `asyncio.run` per call is slow because it tears down and rebuilds a loop each time.

In all three, the right answer is "one background-thread loop, reused across calls." That's `AsyncBridge`. It is the concrete version of the `SyncFacade` pattern from Section 6.

## Required classes

Implement two things in `starter.py`:

### `AsyncBridge`

A class that exposes a sync interface backed by a background-thread event loop.

- `__init__(self)` — create a new event loop with `asyncio.new_event_loop()`, start a daemon thread running `loop.run_forever()`, and wait until the loop is ready to accept work. (Use a `threading.Event` to signal readiness so `__init__` doesn't return before the loop is running.)
- `run(self, coro) -> Any` — submit `coro` to the background loop via `asyncio.run_coroutine_threadsafe`, block on the result, and return it. Exceptions raised inside the coroutine must propagate to the caller. Must be callable from any thread (including concurrently from multiple threads).
- `close(self) -> None` — schedule `self._loop.stop()` via `call_soon_threadsafe`, join the thread, and close the loop. Calling `close()` a second time must be a no-op (no exception). After close, further `run()` calls may raise `RuntimeError`.
- `__enter__(self) -> "AsyncBridge"` — return `self`.
- `__exit__(self, exc_type, exc, tb) -> None` — call `close()`.

### `await_blocking(fn, *args, timeout=None)`

A module-level async helper — the inverse direction of `AsyncBridge`. Wraps a blocking sync function as an awaitable, with an optional timeout.

- `async def await_blocking(fn, *args, timeout=None)` — submit `fn(*args)` via `asyncio.to_thread` and await the result. If `timeout` is not `None`, wrap the wait in `asyncio.wait_for(..., timeout=timeout)`. On timeout, propagate `asyncio.TimeoutError`. The wrapped thread may continue running after a timeout (Python threads are not cancellable) — that is an accepted limitation; document it with a comment.

## Rules

- Python 3.12+.
- Standard library only (`asyncio`, `threading`, `concurrent.futures`). No third-party packages.
- `AsyncBridge.run` must use `asyncio.run_coroutine_threadsafe`, not `asyncio.run` (starting a new loop per call defeats the whole point).
- `AsyncBridge.close` must not raise on a double-close.
- `await_blocking` must use `asyncio.to_thread` for the blocking dispatch.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it through the course runner (which discovers top-level `def test_*` functions).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — waiting for the loop to be ready</summary>

`loop.run_forever()` doesn't signal "I'm running" — it just runs. If `__init__` returns before the loop is actually accepting work, a fast-follow `run(coro)` can race and land before the loop is ready. The fix is a `threading.Event`:

```python
def _run(self):
    asyncio.set_event_loop(self._loop)
    self._loop.call_soon(self._ready.set)   # scheduled to run on loop start
    self._loop.run_forever()
```

In `__init__`, after starting the thread, `self._ready.wait()` before returning. The `call_soon` callback only fires once the loop is actually iterating, so the Event is a reliable "loop is live" signal.

</details>

<details>
<summary>Hint 2 — the shape of run()</summary>

```python
def run(self, coro):
    future = asyncio.run_coroutine_threadsafe(coro, self._loop)
    return future.result()
```

That's it. `run_coroutine_threadsafe` is designed for exactly this: it is thread-safe to call from any thread, and the returned `concurrent.futures.Future` has a blocking `.result()` that re-raises any exception the coroutine raised. You do not need to catch and re-raise — `Future.result()` does it for you.

</details>

<details>
<summary>Hint 3 — clean shutdown</summary>

`loop.stop()` is not thread-safe. The correct way to stop a loop from another thread is:

```python
self._loop.call_soon_threadsafe(self._loop.stop)
self._thread.join()
self._loop.close()
```

`call_soon_threadsafe` schedules the stop to run on the loop's thread at the next iteration; the loop's `run_forever` then exits; the thread finishes and can be joined; finally the loop is closed to release resources.

For double-close, guard with a flag:

```python
def close(self):
    if self._closed:
        return
    self._closed = True
    # ...actual shutdown...
```

</details>

<details>
<summary>Hint 4 — await_blocking with timeout</summary>

`asyncio.to_thread(fn, *args)` gives you an awaitable. `asyncio.wait_for(awaitable, timeout)` wraps it with a timeout. Together:

```python
async def await_blocking(fn, *args, timeout=None):
    coro = asyncio.to_thread(fn, *args)
    if timeout is None:
        return await coro
    return await asyncio.wait_for(coro, timeout=timeout)
```

Caveat you should add as a comment: Python threads cannot be cancelled from the outside. If the wrapped function blocks for 10 seconds and you set `timeout=1`, `asyncio.wait_for` will raise `TimeoutError` after 1 second — but the underlying thread keeps running until the sync call naturally returns. That thread will then put its result onto a dead future and it will be discarded. This is a known limitation, not a bug.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/28-mixing-sync-async/`
