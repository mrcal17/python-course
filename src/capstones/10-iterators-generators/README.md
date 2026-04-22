# Module 10 Capstone: `jsonl_pipeline`

## Goal

Build a small library of composable generator functions that form a streaming pipeline over a JSON-Lines file. Each stage — read, filter, select, batch, tee-and-count, summarize, top-N — is a generator (or consumes one). Chained together, they let you process a multi-gigabyte input using constant memory, because at no point does the whole stream sit in RAM.

## Why it matters

This is the working pattern behind ETL jobs, log processors, record-processing backends, and the data-loading layers of ML pipelines. The core insight from the module — iterators are pull-based, lazy, and composable — turns into a concrete practice: write each transformation as a generator, chain them, push values through. The contrast with the naive "load the whole file into a list, then `.filter`, then `.map`, then `.top(n)`" approach is stark: one version streams and scales, the other OOMs on anything serious.

By the end you'll have a tiny library that accepts any iterable of dicts and exposes a handful of pipeline stages that compose freely. Every non-aggregating stage stays lazy. You'll prove laziness with a test that pipes an *infinite* stream through several stages, bounds the result with `islice`, and completes in milliseconds.

## Required functions

Implement each of the following in `starter.py`:

- `read_jsonl(path: str | Path) -> Iterator[dict]` — open a JSON-Lines file and yield one parsed dict per line. Must be a generator (the file stays open while values are being pulled; close cleanly when exhausted).
- `filter_records(records, predicate) -> Iterator[dict]` — yield only records where `predicate(record)` is truthy. Lazy.
- `select_fields(records, fields) -> Iterator[dict]` — yield dicts with only the named fields. Missing fields are simply absent from the output dict (no `KeyError`). Lazy.
- `batch(records, size) -> Iterator[list[dict]]` — yield lists of `size` records. The final batch may be smaller. `size` must be >= 1; raise `ValueError` otherwise. Lazy.
- `tee_and_count(records) -> tuple[Iterator[dict], Callable[[], int]]` — return `(passthrough, count_fn)`. Pulling from `passthrough` yields the same values as `records` in the same order; `count_fn()` returns how many values have been pulled so far. Must NOT eagerly consume `records`.
- `summarize(records, by: str, agg: str) -> dict` — consume `records` and return `{group_key: aggregated_value}`. `agg` is one of `"count"`, `"sum:<field>"`, `"avg:<field>"`, `"min:<field>"`, `"max:<field>"`. Records missing the `by` field go into a `None` bucket; records missing the aggregated field are skipped for that record's contribution (but still counted for `"count"`).
- `top_n(records, key_fn, n) -> list[dict]` — return the `n` records with the largest `key_fn(record)` values, in descending order of key. Use `heapq.nlargest`. Ties broken by insertion order (stable).

## Rules

- Python 3.12+.
- Standard library only. `json`, `heapq`, `itertools`, `pathlib`, `collections`, `typing` are fair game. No third-party packages.
- `from __future__ import annotations` at the top of `starter.py`.
- Non-aggregating stages (`filter_records`, `select_fields`, `batch`, `tee_and_count`, `read_jsonl`) must remain lazy — chaining them must not materialize the whole stream. There's a test that chains them on an infinite input; it must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — `read_jsonl` and keeping the file open</summary>

A generator function that opens a file and `yield`s lines keeps the file open for the lifetime of the generator. The `with open(...) as f:` block inside the generator body is still the right pattern — when the generator is fully consumed (or garbage-collected), the `with` block unwinds and closes the file. You do not need a separate close step.

One small subtlety: skip blank lines if you want the tests to tolerate a trailing newline at EOF. `line.strip()` and an early `continue` on empty lines is fine.

</details>

<details>
<summary>Hint 2 — `batch` without materializing</summary>

`itertools.islice(it, n)` pulls at most `n` values from iterator `it`. Wrap it in `list(...)` to grab one batch at a time, then loop until the batch comes back empty. Don't call `list(records)` up front — that defeats the point. The pattern:

```
it = iter(records)
while True:
    chunk = list(islice(it, size))
    if not chunk:
        return
    yield chunk
```

</details>

<details>
<summary>Hint 3 — `tee_and_count` with a closure</summary>

`itertools.tee` is a red herring here — it doesn't give you a count hook. What you want is a generator that increments a counter each time it yields, plus an inner function that reads the counter. A mutable container (or `nonlocal`) carries the state:

```
def tee_and_count(records):
    count = 0
    def gen():
        nonlocal count
        for r in records:
            count += 1
            yield r
    def get_count():
        return count
    return gen(), get_count
```

Note that `get_count()` reflects values *pulled*, not values the source has produced — laziness is preserved.

</details>

<details>
<summary>Hint 4 — `summarize` and aggregators</summary>

Parse `agg` once into `(op, field_or_none)` — e.g. `"sum:price"` becomes `("sum", "price")`, `"count"` becomes `("count", None)`. Then walk `records` once, updating a per-group accumulator. For `"avg"` keep a running `(total, n)` and divide at the end. Skip records where the `by` field is missing (put them under `None`) or, for non-count aggs, where the aggregated field is missing.

</details>

<details>
<summary>Hint 5 — `top_n` with `heapq.nlargest`</summary>

`heapq.nlargest(n, iterable, key=...)` is exactly what you want. It's O(k log n) for k items and uses a heap of size n internally, so it handles huge inputs without materializing them (it pulls lazily). Pass `key=key_fn` directly.

</details>

## Reference

See the module sections for refreshers on each primitive.
