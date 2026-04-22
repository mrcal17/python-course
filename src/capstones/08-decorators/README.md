# Module 8 Capstone: `decolib`

## Goal

Build a small suite of three production-shaped decorators that each solve a real concern and, together, demonstrate the decorator patterns from this module:

- `@timed(label=None)` — record wall-clock duration of each call.
- `@retry(max_attempts=3, exceptions=(Exception,), backoff=0)` — retry on listed exceptions, optionally sleeping between attempts.
- `@cached_with_expiry(seconds)` — memoize by argument tuple, but expire cached entries after `seconds`.

All three must work as plain decorators and *also* compose cleanly when stacked on the same function.

## Why it matters

These three patterns — measurement, recovery, memoization — cover a huge fraction of real decorator use. Every logging stack has something like `@timed`. Every network client has something like `@retry`. Every codebase with expensive idempotent calls has something like `@cached_with_expiry`. Writing them once, carefully, is worth it: each of the three has at least one sharp edge (resetting state, not swallowing the last exception, dealing with non-hashable arguments, preserving signatures) that people get wrong the first time.

Beyond the individual decorators, the stacking requirement is the real lesson. When you put `@timed @retry(3) @cached_with_expiry(60) def fetch(...)` on a function, each layer has to do its job without tripping the others. That only works if each decorator (a) uses `functools.wraps`, (b) transparently forwards `*args, **kwargs`, and (c) returns whatever the wrapped function returned. Those three habits are the entire discipline.

## Required behavior

Implement the three decorators in `starter.py`. Each sits in the `decolib` module namespace (just the single file).

### `@timed(label=None)`

- Records the wall-clock duration of each call using `time.perf_counter`.
- Keeps a class-level (or module-level) `stats` mapping: `timed.stats[func_name]` is a list of durations in seconds, in call order.
- If `label` is provided, use it as the key; otherwise use `func.__name__`.
- Must preserve the wrapped function's metadata (name, docstring, signature) via `functools.wraps`.
- Returning from the decorated function returns the original return value unchanged.

Usage:

```python
@timed()
def work():
    return 42

@timed(label="slow_call")
def other():
    ...

work()
work()
# timed.stats["work"] is now a list of two floats
```

### `@retry(max_attempts=3, exceptions=(Exception,), backoff=0)`

- Retries up to `max_attempts` times if the function raises any of the listed `exceptions`.
- If `backoff > 0`, sleeps `backoff` seconds between attempts (linear, not exponential — exponential is a reasonable extension, but keep this simple).
- On final failure, re-raises the last caught exception (not a synthetic `RuntimeError`).
- Does *not* catch exceptions that aren't listed in `exceptions`.
- Preserves metadata via `functools.wraps`.

Usage:

```python
@retry(max_attempts=5, exceptions=(ConnectionError,), backoff=0.1)
def fetch():
    ...
```

### `@cached_with_expiry(seconds)`

- Memoizes return values keyed by the call's `(args, frozenset(kwargs.items()))` tuple.
- Entries expire `seconds` seconds after they were inserted; an expired entry is re-computed and re-cached with a fresh timestamp.
- If any argument is not hashable, raise `TypeError` with a clear message (or fall back to a no-cache call — your choice, as long as the tests accept your decision).
- Preserves metadata via `functools.wraps`.

Usage:

```python
@cached_with_expiry(seconds=5)
def expensive(x):
    ...
```

### Stacking

All three decorators must compose. In particular, this must work (see the integration test):

```python
@timed()
@retry(max_attempts=3, exceptions=(ValueError,))
@cached_with_expiry(seconds=10)
def flaky_compute(x):
    ...
```

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- Async functions are out of scope — assume every decorated function is synchronous.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the three-layer shape for parameterized decorators</summary>

Each of the three decorators takes configuration arguments, so each has three nested layers: an outer factory that takes config, a middle decorator that takes the function, and an inner wrapper that runs on every call. The outer factory closes over the config; the inner wrapper closes over both the config and the function.

If you find yourself trying to accept the function as the first positional argument to the outer factory, you're writing a no-args decorator instead. Keep the shapes separate.

</details>

<details>
<summary>Hint 2 — `functools.wraps` on every wrapper</summary>

The inner wrapper in each decorator should start with `@functools.wraps(func)`. This is how the tests that check `__name__` and `__doc__` pass. Skipping it breaks introspection and most frameworks that read metadata.

</details>

<details>
<summary>Hint 3 — storing stats on the decorator itself</summary>

`timed.stats` is accessed as an attribute on the decorator function. The simplest implementation is a module-level dict that the decorator appends into, keyed by function name (or the `label`). In Python, functions are objects, so `timed.stats = {}` at module scope is fine. `defaultdict(list)` from `collections` makes the append logic trivial.

</details>

<details>
<summary>Hint 4 — `retry` must re-raise the right exception</summary>

Loop `max_attempts` times. On success, `return` immediately. On an exception of the configured types, record it and continue. After the loop, *re-raise the last exception you caught* — not a new `RuntimeError`, and not the first exception, the last. The caller wants the real failure reason from the final attempt.

```python
last_exc = None
for _ in range(max_attempts):
    try:
        return func(*args, **kwargs)
    except exceptions as e:
        last_exc = e
        if backoff > 0:
            time.sleep(backoff)
raise last_exc
```

(That sketch skips a subtle timing question: should the decorator sleep *after* the final failing attempt? The tests say no — no sleep after the last attempt, because you're about to raise.)

</details>

<details>
<summary>Hint 5 — cache key construction</summary>

A safe key is `(args, frozenset(kwargs.items()))`. Using `frozenset` handles kwargs order-insensitively, so `f(a=1, b=2)` and `f(b=2, a=1)` hit the same cache entry — which is what you usually want.

For hashability: try-except around the dict lookup with `TypeError`. If the key isn't hashable (e.g., a list was passed), either raise `TypeError` with a useful message, or fall through and compute without caching. Either is defensible; the tests will tolerate either behavior as long as it's predictable.

</details>

<details>
<summary>Hint 6 — stacking</summary>

Stacking only works if each decorator (a) uses `functools.wraps`, (b) forwards `*args, **kwargs` transparently, and (c) returns whatever `func` returned. If you do all three in all three decorators, stacking "just works" — no special plumbing is needed.

A sanity check: when `@timed()` is outermost and `@cached_with_expiry(60)` is innermost, a cache hit should be timed too (and should be fast — that's the whole point). Both behaviors should fall out naturally from correct per-decorator behavior.

</details>

## Reference

See the module for concept refreshers on `functools.wraps`, parameterized decorators, and stacking order.
