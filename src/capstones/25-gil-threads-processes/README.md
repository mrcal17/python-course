# Module 25 Capstone: `parallel_map`

## Goal

Build a small parallel-map utility on top of `concurrent.futures`. The function:

```python
parallel_map(fn, items, workers, mode, cancel_event=None)
```

accepts a callable, an iterable of inputs, a worker count, and a `mode` that is either `"thread"` or `"process"`. It returns a list of results in the **same order as the inputs**, propagates exceptions from workers back to the caller, and supports cooperative cancellation through a `threading.Event`.

This is the shape of a real utility — every mature Python codebase that does any concurrency ends up writing one of these. The exercise makes you nail down four things that matter:

1. Picking the right executor for a given workload.
2. Preserving input ordering of results even when workers finish out of order.
3. Propagating worker exceptions without losing context.
4. Clean cancellation that doesn't leave workers orphaned.

You'll also write a small benchmark that compares thread-mode vs process-mode on a CPU-bound function and an I/O-bound function, and verify that process-mode genuinely beats thread-mode on CPU-bound work — the thing the GIL would otherwise prevent.

## Why it matters

The choice between threads and processes, and between a manual dispatch and a pool, is the single most impactful concurrency decision you'll make in Python. A correct `parallel_map` hides the executor choice behind a string — the caller swaps `"thread"` for `"process"` and the rest of their code doesn't change. That symmetry is exactly what `concurrent.futures` was designed for; your job is to stitch ordering, exception handling, and cancellation on top of it cleanly.

## Required behavior

Implement `parallel_map` with this signature (see `starter.py` for the skeleton):

```python
def parallel_map(
    fn,
    items,
    workers: int,
    mode: str,                              # "thread" or "process"
    cancel_event: threading.Event | None = None,
) -> list:
    ...
```

Semantics:

- **Ordered results.** `parallel_map(fn, [a, b, c], ...)` returns `[fn(a), fn(b), fn(c)]` in that order, regardless of which worker finishes first.
- **Exception propagation.** If any `fn(item)` raises, `parallel_map` raises the same exception (the first one encountered) after its workers have stopped.
- **Mode selection.** `mode="thread"` uses `ThreadPoolExecutor`, `mode="process"` uses `ProcessPoolExecutor`. Anything else raises `ValueError`.
- **Cancellation.** If `cancel_event` is provided and gets `.set()` during execution, `parallel_map`:
  - Stops submitting new tasks (items not yet submitted are skipped).
  - Lets already-submitted in-flight tasks finish naturally.
  - Raises `CancelledError` (defined in the starter) instead of returning a partial list.

Also implement a small benchmarking helper, `benchmark_modes(fn, items, workers)`, that times `parallel_map` in both `"thread"` and `"process"` modes on the same inputs and returns `(thread_seconds, process_seconds)`.

## Rules

- Python 3.12+.
- Standard library only — no third-party packages.
- `concurrent.futures` is the designed entrypoint; use it.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

> Note: the process-mode tests actually spawn Python subprocesses. They run in a few seconds on a modern machine but won't work in Pyodide (no subprocess support). Run them natively.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — picking the executor from the mode string</summary>

`concurrent.futures` exports `ThreadPoolExecutor` and `ProcessPoolExecutor` with identical APIs. A small dispatch at the top of `parallel_map` can pick the class based on `mode`, and the rest of the function is executor-agnostic.

</details>

<details>
<summary>Hint 2 — ordered results</summary>

Two options. (a) `list(pool.map(fn, items))` already preserves input order and re-raises the first exception. (b) Manual: `submit` each item and remember its index, then `as_completed` or wait on all futures and write each result into a pre-allocated `results = [None] * len(items)` at the right index. Option (a) is cleanest for the no-cancellation case.

</details>

<details>
<summary>Hint 3 — cancellation with `submit`</summary>

`pool.map` doesn't give you a way to stop submitting mid-stream. For cancellation you'll want `submit` in a loop and check `cancel_event.is_set()` before each submission. Already-submitted futures keep running — you don't forcibly kill them — and you collect their results (or exceptions) afterward. Then raise `CancelledError` instead of returning a partial list.

</details>

<details>
<summary>Hint 4 — exception propagation with `submit`</summary>

When you collect futures with `submit`, calling `future.result()` on one that raised will re-raise that exception. The ordered-result pattern is: submit each item, remember the list of futures in order, and iterate through them calling `.result()` — which is exactly what `pool.map` does for you internally.

</details>

<details>
<summary>Hint 5 — the benchmark</summary>

For the CPU-bound case you want a `fn` that does enough pure-Python work that process-pool startup is amortized. A loop like `sum(i*i for i in range(N))` with `N` around 500,000 to a few million, submitted a few dozen times, is typical. For the I/O-bound case, `time.sleep(0.1)` is the canonical stand-in for a blocking syscall. Use `time.perf_counter()` for timing.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/25-gil-threads-processes/index.mdx`
