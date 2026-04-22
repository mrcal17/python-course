# Module 3 Capstone: `DataPipeline`

## Goal

Build a small stream-oriented data processor: filter, project, group, rank, and summarize a sequence of record-like rows (think CSV rows represented as dicts). The implementation must use **exclusively comprehensions and generator expressions** — no explicit `for` statements in the function bodies, no `map`, no `filter`, no `functools.reduce`. The point is to build fluency with the expression-shaped forms across the full lifecycle of a data transformation: lazy filtering, field selection, eager grouping, top-N ranking, and aggregated summaries.

## Why it matters

In real data code, "filter, transform, group, aggregate" is the bread-and-butter pipeline. Doing it with comprehensions and generator expressions gives you two properties for free: lazy evaluation where it matters (`filter_rows` and `project` stream, so you can chain them over huge or infinite inputs), and a shape that reads like the transformation itself, not like the mechanics of the transformation. Once you've internalized this pattern you'll see it everywhere — it's the core of tools like `toolz`, the basis of pandas' method chaining, and the idiomatic way to process any row-oriented dataset in pure Python before you reach for a library.

## Functions to implement

Each row is a `dict[str, Any]` (keys are field names). All functions live in `starter.py`.

- `filter_rows(rows, predicate) -> generator` — lazy. Yield rows where `predicate(row)` is truthy. Must not consume `rows` eagerly.
- `project(rows, fields) -> generator` — lazy. Yield a new dict containing only the listed `fields` for each row. Missing fields are skipped (do not raise).
- `group_by(rows, key_fn) -> dict[Any, list[dict]]` — eager. Return a dict mapping `key_fn(row)` to the list of rows that produced that key. Order within each group matches input order.
- `top_n(rows, key_fn, n) -> list[dict]` — eager. Return the top `n` rows by `key_fn`, descending. Ties broken arbitrarily. If `n` exceeds the input length, return all rows sorted.
- `summarize(rows, by, agg) -> dict[Any, Any]` — eager. Group rows by `by` (a string key name), then apply `agg` (a callable taking a list of rows) to each group's row list. Returns `{group_key: agg(group_rows)}`.

## Rules

- Python 3.12+.
- Standard library only (the tests run under Pyodide; no `pandas`, no third-party packages).
- **No `for` statements** and **no `while` statements** in function bodies. Comprehensions (which internally use `for`-clauses) are allowed and expected.
- **No `map`, `filter`, `functools.reduce`** calls.
- **No `.append`** on a manually-built list, and no mutable-accumulator patterns. If you're tempted to write `result = []; ...; result.append(x)` in a loop, that's the anti-pattern the capstone is training against.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — what shape does `filter_rows` need to have?</summary>

If `filter_rows` must not consume `rows` eagerly, it cannot build a list and return it. A generator expression returned directly — `return (row for row in rows if predicate(row))` — solves this in one line. The result is lazy, single-pass, and chains cleanly into other generator expressions.

</details>

<details>
<summary>Hint 2 — `project` and missing fields</summary>

A dict comprehension inside a generator expression is the idiom. For each incoming row, yield a dict built from the fields that actually exist: `{f: row[f] for f in fields if f in row}`. Wrap that in a generator expression over `rows` and you have `project` in two lines.

</details>

<details>
<summary>Hint 3 — `group_by` without a loop</summary>

This is the trick of the capstone. You cannot use an accumulator loop, but you can still build a dict in one expression. For each *unique* key value in the input, collect the rows that produced it:

```
keys = {key_fn(row) for row in rows}
return {k: [row for row in rows if key_fn(row) == k] for k in keys}
```

This is O(n·k) instead of the O(n) accumulator version, but it's a pure-expression form — exactly what the capstone is testing. For large inputs you'd reach for `collections.defaultdict(list)` and a loop, or `itertools.groupby` on sorted input; here, we're practicing comprehensions.

Note: if `rows` is an iterator (not a list), you must materialize it first (`rows = list(rows)`) before scanning it twice. That eager materialization is fine for `group_by` — grouping is inherently eager.

</details>

<details>
<summary>Hint 4 — `top_n` and `sorted`</summary>

`sorted(rows, key=key_fn, reverse=True)[:n]` is the whole function. Sorting is inherently eager, so materializing the input is fine. The slice handles the "n larger than input" case naturally — Python slices do not raise on out-of-range bounds.

</details>

<details>
<summary>Hint 5 — `summarize` composes the others</summary>

`summarize` is `group_by` followed by applying `agg` to each group's rows. A dict comprehension does both:

```
groups = group_by(rows, lambda r: r[by])
return {k: agg(v) for k, v in groups.items()}
```

Or inline the grouping into a single expression if you prefer.

</details>

## Reference

See Module 3 sections for the comprehension and generator expression forms.
