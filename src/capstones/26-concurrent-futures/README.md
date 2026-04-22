# Module 26 Capstone: `RateLimitedExecutor`

## Goal

Build a thin wrapper around `concurrent.futures.ThreadPoolExecutor` that adds a **rate limit**: at most `rate_per_second` tasks may *start executing* per second, no matter how many workers are available or how quickly callers submit work. The public API mirrors the executor API — `submit`, `map`, `shutdown`, context-manager support — so code already written against a `ThreadPoolExecutor` can drop in your wrapper unchanged.

```python
with RateLimitedExecutor(max_workers=8, rate_per_second=5) as executor:
    futures = [executor.submit(call_api, x) for x in inputs]
    results = [f.result() for f in futures]
```

Without the rate limit, a pool of 8 workers happily fires 8 API calls in the first millisecond. With the rate limit set to 5/s, it starts at most 5 per second regardless — exactly the thing you need when fanning out calls to a rate-capped external service.

## Why it matters

The token-bucket pattern is the canonical way to enforce a rate cap. Real systems use it constantly: cloud SDKs embed it, API gateways enforce it, crawlers respect it, test-harness mocks simulate it. The token bucket also pairs naturally with a worker pool: the pool gives you concurrency (up to `max_workers` tasks in flight at once), and the bucket independently enforces how quickly new tasks may *enter* that in-flight state. They are two separate knobs — concurrency and throughput — and real workloads tune them separately.

Implementing this yourself teaches two things that go beyond the specific bucket algorithm. First, how to **compose** a small, focused concurrency primitive with `concurrent.futures` without reimplementing its machinery (you still use `ThreadPoolExecutor` underneath). Second, how to **own a lifecycle** — your class holds an executor and optionally a background thread; both must shut down cleanly on exit including the exceptional path. Getting that right is a real skill.

## Required behavior

Implement `RateLimitedExecutor` in `starter.py` with:

- `RateLimitedExecutor(max_workers, rate_per_second)` — construct. `max_workers` is passed through to a `ThreadPoolExecutor`. `rate_per_second` must be a positive number (int or float); `float('inf')` means "no limit."
- `submit(fn, *args, **kwargs) -> Future` — same signature and return type as `ThreadPoolExecutor.submit`. The returned `Future` must eventually resolve with `fn(*args, **kwargs)`, or re-raise the exception that `fn` raised, via `.result()`.
- `map(fn, iterable, *, timeout=None) -> Iterator` — same shape as `ThreadPoolExecutor.map`. Results yielded in input order. (You may ignore the `chunksize` argument; threads don't use it.)
- Context-manager support: `__enter__` returns `self`; `__exit__` calls `self.shutdown(wait=True)` and returns a falsy value so exceptions propagate.
- `shutdown(wait=True, cancel_futures=False)`:
  - Stops accepting new submissions. Any `submit` after shutdown raises `RuntimeError`.
  - If `cancel_futures=True`, cancels all futures that have not yet started executing (i.e. those still waiting for a token or still sitting in the underlying pool).
  - If `wait=True`, blocks until all non-cancelled tasks have completed.
  - Calling `shutdown` a second time is a no-op.
- **Rate enforcement.** Across the lifetime of the executor, no more than `rate_per_second` tasks may start executing in any one-second sliding (or refilled-bucket) window. A simple token-bucket with an initial bucket of size `rate_per_second` and a refill rate of `rate_per_second` tokens per second is a correct implementation.
- **Exception propagation.** If `fn` raises inside a worker, `future.result()` must re-raise the exception exactly as a regular `ThreadPoolExecutor` would.
- **Thread safety.** Multiple threads may call `submit` concurrently on the same `RateLimitedExecutor` instance.

### Constraints

- Python 3.12+, standard library only.
- `from __future__ import annotations` at the top of `starter.py`.
- Use `concurrent.futures.ThreadPoolExecutor` internally — do not re-implement a thread pool.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it via the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — token bucket essentials</summary>

A token bucket has two parameters: **capacity** (max tokens it can hold) and **refill rate** (tokens added per second). Each task consumes one token before running; if the bucket is empty, the caller waits until the next refill.

For this capstone, a bucket with `capacity = rate_per_second` and `refill_rate = rate_per_second` is fine. The bucket starts full, which means the first `rate_per_second` tasks burst through immediately — after that, tasks are spaced out to the rate.

Implementation sketch: record the last refill time. On each `acquire()`, compute elapsed seconds, add `elapsed * refill_rate` tokens to the current count (capped at capacity), then if there's >= 1 token, consume one and return; otherwise sleep until the next token is available and try again.

</details>

<details>
<summary>Hint 2 — where does the wait happen?</summary>

You have a choice: the `acquire()` call can block in the **submitting thread** (before you hand the work to the pool), or in the **worker thread** (the worker calls `acquire()` at the top of the wrapped task). Either is correct. Worker-side is usually cleaner because:

- It doesn't block `submit`, so submitting many tasks is cheap.
- It lets you cancel pending-but-not-yet-acquired futures cleanly (they just never run).
- Work naturally queues up in the underlying pool.

Worker-side looks like:

```python
def wrapper(*args, **kwargs):
    self._bucket.acquire()   # blocks until a token is available
    return fn(*args, **kwargs)

return self._executor.submit(wrapper, *args, **kwargs)
```

</details>

<details>
<summary>Hint 3 — thread-safe bucket with a lock and a condition</summary>

A threading.Lock around the bucket state is sufficient for a first pass. For waking threads up when tokens refill, a `threading.Condition` is the clean primitive:

```python
with self._cond:
    while not self._try_consume_one():
        wait_time = self._time_until_next_token()
        self._cond.wait(timeout=wait_time)
```

Where `_try_consume_one` refills based on elapsed time and decrements if >= 1 token. Callers wake up periodically (driven by the timeout), recheck, and either consume-and-leave or wait again.

Simpler alternative: each acquirer computes how long to sleep to the next token, calls `time.sleep(...)` outside the lock, then retries. Less elegant but trivially correct.

</details>

<details>
<summary>Hint 4 — shutdown with cancel_futures</summary>

`ThreadPoolExecutor.shutdown(wait=True, cancel_futures=True)` (Python 3.9+) already cancels any tasks still sitting in the pool's queue. So you can mostly delegate: when a caller does `RateLimitedExecutor.shutdown(cancel_futures=True)`, pass that through to the underlying executor.

The one thing to be careful about: after shutdown, `submit` must raise `RuntimeError` rather than silently accept work. Maintain a `self._shutdown` flag, check it at the top of `submit`, and raise if set. Guard the flag with your lock so a concurrent `shutdown()` and `submit()` can't both slip through.

</details>

<details>
<summary>Hint 5 — delegating `map`</summary>

You don't have to reimplement `map`. Given that `submit` already does the right thing, a perfectly acceptable `map` is:

```python
def map(self, fn, iterable, *, timeout=None):
    futures = [self.submit(fn, item) for item in iterable]
    # Yield in input order, like ThreadPoolExecutor.map.
    def _iter():
        for f in futures:
            yield f.result(timeout=timeout)
    return _iter()
```

That's semantically close enough to `ThreadPoolExecutor.map` for the tests and shows you understand that `map` is `submit` + consumption-in-order.

</details>

<details>
<summary>Hint 6 — exception propagation</summary>

If your worker wrapper is

```python
def wrapper(*args, **kwargs):
    self._bucket.acquire()
    return fn(*args, **kwargs)
```

then exceptions from `fn` propagate naturally: the wrapper doesn't catch them, `ThreadPoolExecutor` stashes them on the future, and `.result()` re-raises. You do not need to try/except inside the wrapper — and you probably shouldn't, because catching would swallow exceptions and callers would lose them.

</details>

## Reference

See the module sections for refreshers: executor basics and the context-manager lifecycle (section 1), the `Future` state machine (section 2), `submit` vs `map` (section 4), exception propagation (section 5), and pool tuning / worker initialization (section 6).
