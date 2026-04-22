# Module 33 Capstone: Profile and fix `slow.py`

## Goal

You are given a working but deliberately-slow program, `slow.py`. Your job is to:

1. Profile it with the tools from this module and identify its bottlenecks.
2. Write `fast.py` with the same public API that produces identical results on the same fixtures.
3. Make `fast.py` at least 5x faster than `slow.py` on the tests' inputs (measured via `time.perf_counter`).
4. Write up what you found in `PROFILING_NOTES.md` (template provided).

The slow program reads a JSONL file of events, deduplicates records by a key, and computes a per-category rollup. Its behavior is correct; its performance is not. There are several independent bottlenecks — you'll probably find at least three.

## Why it matters

This is the loop you'll run on real code over and over: you inherit something slow, you profile it, you identify concrete call patterns that are eating time, you fix the ones that matter, you re-measure. The skill is knowing which tool to reach for and trusting the profile over your intuition — because your intuition will often be wrong about where the time actually goes.

## The API you must preserve

`slow.py` exports one function:

```python
def analyze(path: str) -> dict:
    """
    Read a JSONL file at `path`. Each line is a JSON object with at least
    the keys "id" (string), "category" (string), "value" (number), and
    "tags" (list of strings).

    Deduplicate by "id" — if the same id appears multiple times, keep the
    FIRST occurrence only.

    Return a dict of the shape:
        {
            "by_category": {category: {"count": int, "total": float}, ...},
            "unique_count": int,          # number of distinct ids after dedup
            "tag_counts": {tag: int, ...} # count of each tag across kept records
        }
    """
```

`fast.py` must export an `analyze` with the same signature and identical return value on the fixtures.

## Rules

- Python 3.12+.
- Standard library only.
- Do not modify `slow.py` or `tests.py`.
- `fast.py` is the only file you write code in.
- All tests in `tests.py` must pass, including the timing tests.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or through the course runner, which discovers top-level `def test_*` functions in `tests.py`.

## Suggested workflow

Try it yourself before peeking.

<details>
<summary>Hint 1 — profile before you touch anything</summary>

Run `slow.py` once to confirm it works and get a baseline time. Then run it under `cProfile`:

```
python -m cProfile -o baseline.prof -c "from slow import analyze; analyze('fixtures/medium.jsonl')"
```

Load the stats file with `pstats` and sort by both `tottime` and `cumtime`. Write the top 5 rows of each into `PROFILING_NOTES.md` — those are your suspect list.

</details>

<details>
<summary>Hint 2 — think about each suspect separately</summary>

`slow.py` has multiple problems that compound. Resist the urge to rewrite the whole thing in one pass. Instead: pick one hot row from the profile, make the minimum change that fixes it, re-profile, confirm the hot row moved. Then pick the next one.

Common culprits to look for (not the full list):

- A function that is called far more often than it should be.
- A data-structure operation whose per-call cost looks fine but whose *count* is quadratic in input size.
- A standard-library function (compile, loads, etc.) appearing at the top of `tottime` — usually a 'doing it in a loop' problem.

</details>

<details>
<summary>Hint 3 — the timing tests</summary>

The test file includes a speedup test (`fast.py` must be ≥ 5x faster than `slow.py` on the medium fixture) and a scaling test (dedup must scale roughly linearly, not quadratically, between the `small` and `large` fixtures). If you only fix one of the bottlenecks, you'll hit the 5x — but the scaling test will still fail unless you fix the quadratic one specifically. Read the test names before and after each change.

</details>

<details>
<summary>Hint 4 — correctness first</summary>

The correctness tests run `fast.analyze(path)` and `slow.analyze(path)` on the same fixture and assert deep equality. If your `fast.py` produces even a slightly different rollup (wrong dedup, wrong counts, wrong key order in a way that matters), those tests fail before the timing tests ever get a chance. Start by making `fast.py` correct — you can even begin with a straight copy of `slow.py` — and only then optimize.

</details>

## Reference

See the module sections for tool refreshers:

- `sections/1-time-timeit.mdx` for `perf_counter`.
- `sections/2-cprofile.mdx` for running `cProfile` and reading `pstats`.
- `sections/6-methodology.mdx` for the baseline/change/re-measure loop.

After you're done, fill in `PROFILING_NOTES.md` with what you found. That writeup is not graded by tests but is how you'll remember this process the next time.
