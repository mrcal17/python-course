# Module 35 Capstone: Speed Ladder

## Goal

Climb the speed ladder on a deliberately-slow numeric kernel. You're given a pure-Python 2D diffusion simulation — a stencil update that averages each cell's four neighbors, repeated for several timesteps. In pure Python on a reasonably-sized grid, this takes painfully long. You'll write two faster variants:

1. **`fast_numpy.py`** — a NumPy-vectorized version of the same simulation.
2. **`fast_numba.py`** — a numba-jitted version, keeping the nested loops.

All three must produce bit-identical (or float-tolerance-identical) output given the same input. The tests verify correctness *and* ordering: NumPy must be at least 10x faster than pure Python, and numba must be at least competitive with NumPy.

## Why it matters

The three files are the same algorithm written three ways, and the tests force you to think about *why* each rewrite is faster — not just whether it runs. The Python version is slow because every `arr[i][j] = (...)` is dispatched through the Python interpreter. The NumPy version is fast because the averaging is one C loop over contiguous memory. The numba version is fast because `@njit` also compiles the loop to native code, but without giving up the natural stencil-loop syntax (which NumPy's vectorization expresses only with slice gymnastics).

Each tool has a sweet spot; this exercise puts them side by side on the same problem so the differences are concrete, not abstract.

## The problem

Given a 2D grid of `float64` values and a number of timesteps, at each timestep compute a new grid where every interior cell is the average of its four neighbors:

    new[i][j] = (old[i-1][j] + old[i+1][j] + old[i][j-1] + old[i][j+1]) / 4.0

Boundary cells (edges) are held fixed — copy the old value into the new grid unchanged. The timestep is *synchronous*: the new grid depends only on the old grid, not on values being updated within the same step. Return the grid after `n_steps` timesteps.

Signature (the same for all three implementations):

    def diffuse(grid: list[list[float]] | ndarray, n_steps: int) -> list[list[float]] | ndarray

The pure-Python version takes and returns nested lists. NumPy and numba take and return NumPy arrays of `float64`. The tests convert between representations to compare output.

## What's provided

- `slow_py.py` — the pure-Python reference implementation. Do not modify it; the tests use its output as the correctness target.
- `fast_numpy.py` — a stub. You fill in the body.
- `fast_numba.py` — a stub. You fill in the body. If numba is not installed in your environment, leave the stub's `ImportError`-raising branch alone; the tests skip numba assertions when numba isn't available.
- `tests.py` — correctness and speed tests. Do not modify.

## Rules

- Python 3.12+.
- `fast_numpy.py` may import `numpy`.
- `fast_numba.py` may import `numpy` and `numba`.
- `slow_py.py` is stdlib-only and already provided.
- All three must produce equal output (within float tolerance) for every tested grid.
- Tests must pass: `python -m pytest tests.py -v`.
- Do not modify `tests.py` or `slow_py.py`.

## How to run

From this capstone directory:

    pip install numpy numba
    python -m pytest tests.py -v

If numba is not installed, numba-specific tests graceful-skip rather than fail. NumPy tests do not skip — install NumPy.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — why the NumPy version is so much faster</summary>

The trick is to replace the doubly-nested Python `for` loop with slice arithmetic. If `old` is a `(rows, cols)` array, the interior averaging is:

    new[1:-1, 1:-1] = (old[:-2, 1:-1] + old[2:, 1:-1] + old[1:-1, :-2] + old[1:-1, 2:]) / 4.0

Each of those slice expressions is a view, not a copy, and the `+` and `/` happen inside NumPy's C code with zero per-element Python overhead. Boundary cells are left unchanged if you start from `new = old.copy()`.

</details>

<details>
<summary>Hint 2 — the numba version</summary>

Unlike NumPy, numba doesn't force you to rewrite the loop as slices — you can keep the natural nested `for i in range(1, rows-1): for j in range(1, cols-1): ...` shape and `@njit` will compile it to machine code directly. That's often clearer than the slice version, especially for stencils with conditional logic or irregular access patterns.

Signature:

    @numba.njit
    def diffuse(grid, n_steps):
        ...

Use plain `np.empty_like(grid)` or `np.copy(grid)` inside the jitted function; both are supported under `@njit`.

</details>

<details>
<summary>Hint 3 — handling the "numba not installed" case</summary>

The stub looks like:

    try:
        import numba
        HAS_NUMBA = True
    except ImportError:
        HAS_NUMBA = False

    if HAS_NUMBA:
        @numba.njit
        def diffuse(grid, n_steps):
            ...
    else:
        def diffuse(grid, n_steps):
            raise ImportError("numba is required for fast_numba; install with 'pip install numba'")

The tests probe for `HAS_NUMBA` and skip the numba-speed tests when it's `False`.

</details>

<details>
<summary>Hint 4 — why ordering tests are allowed to be noisy</summary>

The tests check `time_python / time_numpy > 10` and `time_numba / time_numpy < some_loose_threshold`. Floating-point benchmarks are noisy, especially on a laptop with background work — so the thresholds are loose (10x instead of expecting 50x, and numba is allowed to be somewhat slower or faster than NumPy rather than strictly faster). The relative ordering is what matters, not the exact numbers.

If you see a speed test fail on your machine, run it two or three times; one-off noise is normal. Persistent failures mean your implementation has a correctness-preserving performance bug — e.g., doing the stencil as one Python-level operation per cell under NumPy.

</details>

## Reference

See the module sections for concept refreshers:

- Section 1 for the "try cheaper fixes first" checklist.
- Section 2 for `@numba.njit` and compilation.
- Section 3 for Cython (not used in this capstone, but a useful comparison).
- Section 6 for the decision flow behind picking each tool.
