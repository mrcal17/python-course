# Module 21 Capstone: DP Solvers Suite

## Goal

Build a small library of classic dynamic-programming solvers. Seven functions, all in one file, each the clean textbook answer to a problem you should recognize on sight by the end of this module. The problems collectively exercise every idea the module covers: 1D and 2D tables, top-down and bottom-up styles, path reconstruction, and tie-breaking when multiple optimal answers exist.

## Why it matters

DP is one of those skills where the gap between "I've seen Fibonacci with `@cache`" and "I can recognize and write this class of algorithm from scratch" is real. The way to close it is reps, on problems that span the canonical recurrence shapes: minimum over choices (coin change), count over choices (coin change count), LIS/Kadane on a single sequence, and alignment/comparison DPs over two sequences (LCS, edit distance). Throw in 0-1 knapsack and you've covered the shapes that interview questions, competitive programming, and most real DP applications are variations on. The goal here is not to memorize solutions — it's to make the pattern-recognition reflex automatic.

## Required API

Implement the following seven functions in `starter.py`:

- **`longest_common_subsequence(s1: str, s2: str) -> str`** — return one valid LCS (any LCS of the correct length whose characters appear in order in both inputs is accepted).
- **`edit_distance(s1: str, s2: str) -> int`** — Levenshtein distance: minimum single-character insertions, deletions, and substitutions.
- **`coin_change_min(coins: list[int], amount: int) -> int | None`** — minimum number of coins summing to `amount`, or `None` if impossible. Each coin usable unlimited times.
- **`coin_change_count(coins: list[int], amount: int) -> int`** — number of distinct unordered combinations (multisets) summing to `amount`.
- **`longest_increasing_subsequence(xs: list[int]) -> list[int]`** — return one valid strictly-increasing subsequence of maximum length.
- **`max_subarray(xs: list[int]) -> tuple[int, int, int]`** — `(best_sum, start_index, end_index)` for the contiguous subarray with the largest sum. `end_index` is inclusive.
- **`knapsack_01(items: list[tuple[int, int]], capacity: int) -> tuple[int, list[int]]`** — 0-1 knapsack. Return `(best_value, indices_chosen)`; any valid optimal subset is accepted.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- Tests accept any valid answer where multiple optima exist (checked structurally — your result is validated as a subsequence, or as a valid subset, etc., not compared for string equality to a reference).

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try each function before peeking. The recurrences in the lecture are the answers — you mostly need to translate them into Python.

<details>
<summary>Hint 1 — LCS path reconstruction</summary>

Fill the full 2D table as in the lecture. Then walk backward from `dp[n][m]`: at each cell, if `s1[i-1] == s2[j-1]`, emit that character and move diagonally; otherwise move to whichever of `dp[i-1][j]` or `dp[i][j-1]` is larger. You build the LCS in reverse, so reverse it before returning.

</details>

<details>
<summary>Hint 2 — coin_change_min for amount 0</summary>

The edge case `amount == 0` should return 0 (zero coins needed), not `None`. Initialize `dp[0] = 0` and the rest to infinity; at the end, return `None` only if the target cell is still infinity.

</details>

<details>
<summary>Hint 3 — coin_change_count loop order</summary>

For *counting combinations* (not sequences), the outer loop must iterate coins and the inner loop must iterate amounts: `for c in coins: for a in range(c, amount + 1): dp[a] += dp[a - c]`. Swapping the loops counts ordered sequences instead — `(1, 2)` and `(2, 1)` would both be counted separately.

</details>

<details>
<summary>Hint 4 — LIS path reconstruction</summary>

For the O(n²) DP, store two parallel arrays: `length[i]` (the LIS length ending at index `i`) and `parent[i]` (the index of the previous element in that LIS, or `-1` for the start). After filling them, find the index with the largest `length[i]`, then walk backward via `parent` to reconstruct the sequence. Reverse before returning.

</details>

<details>
<summary>Hint 5 — max_subarray with indices</summary>

Kadane's classic form gives you the sum but not the indices. Track a candidate start index: when you decide `current = xs[i]` (rather than `current + xs[i]`), the candidate start resets to `i`. When you decide `current = current + xs[i]`, the start is unchanged. When `current > best`, commit the current start and end. At the end, you have the best sum and the indices. Careful with all-negative arrays — the comparison must be `>=` or `>` consistently, and the default must pick something.

</details>

<details>
<summary>Hint 6 — knapsack_01 indices</summary>

Use the 2D table `dp[i][c]` = best value using the first `i` items within capacity `c`. Fill it bottom-up. Then walk backward from `dp[n][capacity]`: if `dp[i][c] != dp[i-1][c]`, item `i-1` was taken, so append `i-1` to the result list and move to `dp[i-1][c - weight[i-1]]`. Otherwise item `i-1` was not taken, move to `dp[i-1][c]`. Reverse the list at the end (optional — order of indices doesn't matter for the tests).

</details>

<details>
<summary>Hint 7 — when in doubt, write the recurrence first</summary>

All seven of these have a recurrence in the lecture. Translate it to code before writing anything else. The loop structure falls out of the recurrence, not the other way around.

</details>

## Reference

See the module sections for concept refreshers:

- `../../content/modules/21-dynamic-programming/sections/1-recognize-dp.mdx`
- `../../content/modules/21-dynamic-programming/sections/2-top-down-memo.mdx`
- `../../content/modules/21-dynamic-programming/sections/3-bottom-up-table.mdx`
- `../../content/modules/21-dynamic-programming/sections/4-1d-problems.mdx`
- `../../content/modules/21-dynamic-programming/sections/5-2d-problems.mdx`
- `../../content/modules/21-dynamic-programming/sections/6-space-optimization.mdx`
