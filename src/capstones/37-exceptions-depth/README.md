# Module 37 Capstone: A Batch Pipeline with Exception Groups

## Goal

Build a small `Pipeline` that runs a list of items through a sequence of stages, collecting per-item errors without aborting the batch, and returns a `PipelineResult` whose failures are reported as an `ExceptionGroup`. A caller can then use `except*` to partition failures by class, or pick off a specific `StageError` attribute to see exactly which stage and which item failed.

By the end, `Pipeline` will support:

- A happy path where every item flows through every stage and all end up in `successes`.
- A partial-failure path where some items fail at some stage, the rest keep going, and the return value includes an `ExceptionGroup` of the per-item `StageError` wrappers.
- A fail-fast path (`run(items, fail_fast=True)`) that raises on the first error instead of collecting.
- Exception chaining via `raise StageError(...) from original`, so the original stage exception is visible in the traceback and on `__cause__`.

## Why it matters

Batch-processing pipelines are everywhere — ETL jobs, CSV importers, API sync loops, message queue consumers. The two worst things they can do are (1) abort on the first failure and lose the next 10,000 items, or (2) silently eat failures and pretend everything succeeded. `ExceptionGroup` (Python 3.11+) lets you take the best of both: continue past a failure like option 1's alternative, but raise a structured report that the caller can partition with `except*` like a proper exception. This capstone is the minimum realistic shape of that pattern.

The chaining part (`raise StageError(...) from original`) is the other half: when a caller reads the traceback for `StageError`, they should see both your wrapper (which tells them the stage and item index) and the original exception (which tells them what actually went wrong). That's the payoff of `from e` and why section 4 insists on it.

## Required classes

Implement these in `starter.py`. You may add helpers, but the public names and signatures below are fixed.

### `StageError(Exception)`

A custom exception class that wraps a per-item failure with context. Required:

- `__init__(self, stage_name: str, item_index: int, original: Exception)` — store `stage_name`, `item_index`, and `original` as attributes, and set a useful string message (e.g. `f"stage {stage_name!r} failed on item {item_index}: {original}"`) by calling `super().__init__(msg)`.
- Attributes accessible: `stage_name`, `item_index`, `original`.

### `PipelineResult`

A `@dataclass`. Required fields:

- `successes: list` — the items that made it through every stage.
- `failures: ExceptionGroup | None` — an `ExceptionGroup` of `StageError` instances if anything failed, else `None`.

(You may type `successes` as `list` or `list[Any]`; `failures` as `ExceptionGroup | None`.)

### `Pipeline`

Required:

- `__init__(self, *stages: Callable[[Any], Any])` — store the stages in order. Each stage is a callable that takes one item and returns the transformed item. Stages may be ordinary functions, lambdas, or any callable.
- `run(self, items: list, fail_fast: bool = False) -> PipelineResult` — process each item through every stage in order.
  - If a stage raises for an item:
    - Wrap the exception as `StageError(stage_name, item_index, original)` with chaining (`raise StageError(...) from original` — or equivalently build the `StageError` and set `__cause__`).
    - If `fail_fast` is `True`: raise the `StageError` immediately (no `PipelineResult` is returned).
    - If `fail_fast` is `False`: record the `StageError` and continue with the *next item*. The failing item does not continue through later stages.
  - An item that passes all stages is appended to `successes` (with its final transformed value).
  - After processing all items, if any failures were recorded, set `failures` to `ExceptionGroup("pipeline failures", [...])`; otherwise `None`.

### Stage naming

`StageError.stage_name` should be the stage callable's `__name__` when present (ordinary functions and `def`-defined functions have it). For lambdas, `__name__` is the string `'<lambda>'`, which is fine — the tests accept that.

## Rules

- Python 3.12+.
- Standard library only.
- Use `raise StageError(...) from original_exc` for chaining (not manual `__cause__` assignment — although both work, `from` is idiomatic).
- Do not catch `BaseException`. Catch `Exception` inside the stage loop.
- `fail_fast=True` must not silently swallow or wrap — it raises the `StageError` directly.
- `PipelineResult.failures` is `None` when there are no failures, not an empty `ExceptionGroup`. (`ExceptionGroup` does not accept an empty list anyway.)
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run through the course test runner.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the inner stage loop with chaining</summary>

For each item, iterate through the stages. When a stage raises, wrap-and-chain:

```python
current = item
for stage in self.stages:
    try:
        current = stage(current)
    except Exception as e:
        raise StageError(stage.__name__, idx, e) from e
```

That `raise ... from e` is the chaining idiom from section 4 of the module. It sets `__cause__ = e` on the `StageError`, so a traceback shows both levels.

To continue past the failure in the non-`fail_fast` case, catch the `StageError` one level up and record it:

```python
try:
    # the for-loop over stages
    ...
except StageError as se:
    failures.append(se)
    break   # or continue the outer for-items loop
else:
    successes.append(current)
```

</details>

<details>
<summary>Hint 2 — building the ExceptionGroup at the end</summary>

After the outer loop over items:

```python
failures_group = ExceptionGroup("pipeline failures", failures) if failures else None
return PipelineResult(successes=successes, failures=failures_group)
```

`ExceptionGroup` rejects an empty list, which is why the `None` case exists.

</details>

<details>
<summary>Hint 3 — fail_fast just raises</summary>

The difference between `fail_fast=True` and `fail_fast=False` is one `if`:

```python
except StageError as se:
    if fail_fast:
        raise
    failures.append(se)
    # fall through: do NOT append to successes for this item
```

The bare `raise` re-raises the `StageError` unchanged, preserving the chain back to the original.

</details>

<details>
<summary>Hint 4 — how a caller uses except*</summary>

Sample caller code (also used in tests):

```python
p = Pipeline(parse_int, double, to_str)
result = p.run(["1", "2", "oops", "4"])
if result.failures:
    try:
        raise result.failures
    except* StageError as eg:
        for se in eg.exceptions:
            print(f"failed at stage {se.stage_name} on item {se.item_index}: {se.original}")
```

You don't have to build that inside the capstone — the `Pipeline` just produces a `PipelineResult` with the group. Consumers decide whether to re-raise, log, or handle with `except*`.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/37-exceptions-depth/`
