from __future__ import annotations

import time

import numpy as np

import slow_py
import fast_numpy
import fast_numba


# ============================================================
# Helpers
# ============================================================

def _make_grid(rows: int, cols: int, seed: int = 0) -> list[list[float]]:
    """Build a deterministic Python-list grid of given shape."""
    rng = np.random.default_rng(seed)
    arr = rng.random((rows, cols)).astype(np.float64)
    return arr.tolist()


def _as_array(grid: list[list[float]]) -> np.ndarray:
    return np.asarray(grid, dtype=np.float64)


def _as_list(arr: np.ndarray) -> list[list[float]]:
    return arr.astype(np.float64).tolist()


def _arrays_close(a, b, tol: float = 1e-9) -> bool:
    a_arr = np.asarray(a, dtype=np.float64)
    b_arr = np.asarray(b, dtype=np.float64)
    if a_arr.shape != b_arr.shape:
        return False
    return bool(np.allclose(a_arr, b_arr, rtol=tol, atol=tol))


def _time_call(fn, *args, warmup: int = 1) -> float:
    """Warm up `warmup` times (discarded), then time one call."""
    for _ in range(warmup):
        fn(*args)
    start = time.perf_counter()
    fn(*args)
    return time.perf_counter() - start


# ============================================================
# slow_py.diffuse — sanity tests on the provided reference
# ============================================================

def test_slow_py_zero_steps_returns_copy():
    g = _make_grid(5, 5, seed=1)
    out = slow_py.diffuse(g, 0)
    assert out == g
    # And it's a copy, not the same list object:
    out[0][0] = 999.0
    assert g[0][0] != 999.0


def test_slow_py_preserves_boundary():
    # After any number of steps, the boundary cells equal the initial grid's boundary.
    g = _make_grid(6, 6, seed=2)
    out = slow_py.diffuse(g, 3)
    rows, cols = len(g), len(g[0])
    for j in range(cols):
        assert out[0][j] == g[0][j]
        assert out[rows - 1][j] == g[rows - 1][j]
    for i in range(rows):
        assert out[i][0] == g[i][0]
        assert out[i][cols - 1] == g[i][cols - 1]


def test_slow_py_one_step_averages_neighbors():
    g = [
        [1.0, 1.0, 1.0],
        [1.0, 0.0, 1.0],
        [1.0, 1.0, 1.0],
    ]
    out = slow_py.diffuse(g, 1)
    assert out[1][1] == 1.0  # average of four 1.0 neighbors


def test_slow_py_tiny_grid_no_interior_is_noop():
    g = [[1.0, 2.0], [3.0, 4.0]]
    assert slow_py.diffuse(g, 5) == g


def test_slow_py_rejects_negative_steps():
    try:
        slow_py.diffuse([[1.0]], -1)
    except ValueError:
        return
    assert False, "expected ValueError for negative n_steps"


# ============================================================
# fast_numpy.diffuse — correctness against slow_py
# ============================================================

def test_numpy_zero_steps_equals_input():
    g = _make_grid(5, 5, seed=3)
    out = fast_numpy.diffuse(_as_array(g), 0)
    assert _arrays_close(out, _as_array(g))


def test_numpy_one_step_matches_slow_py_small():
    g = _make_grid(5, 5, seed=4)
    ref = slow_py.diffuse(g, 1)
    out = fast_numpy.diffuse(_as_array(g), 1)
    assert _arrays_close(out, ref)


def test_numpy_many_steps_matches_slow_py_small():
    g = _make_grid(7, 7, seed=5)
    ref = slow_py.diffuse(g, 10)
    out = fast_numpy.diffuse(_as_array(g), 10)
    assert _arrays_close(out, ref)


def test_numpy_preserves_boundary():
    g = _make_grid(6, 6, seed=6)
    out = fast_numpy.diffuse(_as_array(g), 5)
    arr = _as_array(g)
    assert _arrays_close(out[0, :], arr[0, :])
    assert _arrays_close(out[-1, :], arr[-1, :])
    assert _arrays_close(out[:, 0], arr[:, 0])
    assert _arrays_close(out[:, -1], arr[:, -1])


def test_numpy_does_not_mutate_input():
    g = _make_grid(5, 5, seed=7)
    arr = _as_array(g)
    before = arr.copy()
    fast_numpy.diffuse(arr, 5)
    assert _arrays_close(arr, before)


def test_numpy_rectangular_grid_matches_slow_py():
    g = _make_grid(4, 9, seed=8)
    ref = slow_py.diffuse(g, 4)
    out = fast_numpy.diffuse(_as_array(g), 4)
    assert _arrays_close(out, ref)


def test_numpy_larger_grid_matches_slow_py():
    g = _make_grid(20, 20, seed=9)
    ref = slow_py.diffuse(g, 5)
    out = fast_numpy.diffuse(_as_array(g), 5)
    assert _arrays_close(out, ref)


def test_numpy_returns_float64():
    g = _as_array(_make_grid(5, 5, seed=10))
    out = fast_numpy.diffuse(g, 2)
    assert out.dtype == np.float64


# ============================================================
# fast_numba.diffuse — correctness (skipped if numba unavailable)
# ============================================================

def test_numba_zero_steps_equals_input():
    if not fast_numba.HAS_NUMBA:
        return  # graceful skip
    g = _make_grid(5, 5, seed=11)
    out = fast_numba.diffuse(_as_array(g), 0)
    assert _arrays_close(out, _as_array(g))


def test_numba_one_step_matches_slow_py():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(5, 5, seed=12)
    ref = slow_py.diffuse(g, 1)
    out = fast_numba.diffuse(_as_array(g), 1)
    assert _arrays_close(out, ref)


def test_numba_many_steps_matches_slow_py():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(8, 8, seed=13)
    ref = slow_py.diffuse(g, 10)
    out = fast_numba.diffuse(_as_array(g), 10)
    assert _arrays_close(out, ref)


def test_numba_preserves_boundary():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(6, 6, seed=14)
    out = fast_numba.diffuse(_as_array(g), 5)
    arr = _as_array(g)
    assert _arrays_close(out[0, :], arr[0, :])
    assert _arrays_close(out[-1, :], arr[-1, :])
    assert _arrays_close(out[:, 0], arr[:, 0])
    assert _arrays_close(out[:, -1], arr[:, -1])


def test_numba_does_not_mutate_input():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(5, 5, seed=15)
    arr = _as_array(g)
    before = arr.copy()
    fast_numba.diffuse(arr, 5)
    assert _arrays_close(arr, before)


def test_numba_rectangular_grid_matches_slow_py():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(4, 9, seed=16)
    ref = slow_py.diffuse(g, 4)
    out = fast_numba.diffuse(_as_array(g), 4)
    assert _arrays_close(out, ref)


def test_numba_missing_stub_raises_import_error():
    # If numba isn't installed, calling diffuse must raise ImportError
    # with a clear, actionable message — not NotImplementedError.
    if fast_numba.HAS_NUMBA:
        return
    try:
        fast_numba.diffuse(np.zeros((3, 3), dtype=np.float64), 1)
    except ImportError as e:
        assert "numba" in str(e).lower()
        return
    assert False, "expected ImportError when numba is missing"


# ============================================================
# Cross-implementation agreement
# ============================================================

def test_numpy_and_numba_agree_when_both_available():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(10, 10, seed=17)
    arr = _as_array(g)
    a = fast_numpy.diffuse(arr, 5)
    b = fast_numba.diffuse(arr, 5)
    assert _arrays_close(a, b)


def test_all_three_agree_small():
    g = _make_grid(6, 6, seed=18)
    ref = _as_array(slow_py.diffuse(g, 3))
    np_out = fast_numpy.diffuse(_as_array(g), 3)
    assert _arrays_close(ref, np_out)
    if fast_numba.HAS_NUMBA:
        nb_out = fast_numba.diffuse(_as_array(g), 3)
        assert _arrays_close(ref, nb_out)


# ============================================================
# Speed ordering — the point of this whole capstone
# ============================================================

def test_numpy_faster_than_pure_python_by_10x():
    # Grid and step count chosen so pure Python is visibly slow.
    g = _make_grid(80, 80, seed=19)
    arr = _as_array(g)

    t_py = _time_call(slow_py.diffuse, g, 5, warmup=0)
    t_np = _time_call(fast_numpy.diffuse, arr, 5, warmup=1)

    # Loose 10x threshold to absorb benchmark noise.
    assert t_py > 10 * t_np, (
        f"expected NumPy >= 10x faster than pure Python; "
        f"got python={t_py:.4f}s, numpy={t_np:.4f}s, ratio={t_py / max(t_np, 1e-12):.1f}x"
    )


def test_numba_comparable_or_faster_than_numpy():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(80, 80, seed=20)
    arr = _as_array(g)

    # numba needs warmup calls to pay off the compile cost.
    t_np = _time_call(fast_numpy.diffuse, arr, 5, warmup=1)
    t_nb = _time_call(fast_numba.diffuse, arr, 5, warmup=2)

    # Allow numba to be slower than numpy by up to 2x (noise + loop overhead on
    # tiny grids) but it shouldn't be catastrophically worse. On most setups
    # numba is actually faster than the NumPy slice version at this size.
    assert t_nb < 2.0 * t_np, (
        f"numba should be within 2x of numpy; got numpy={t_np:.4f}s, numba={t_nb:.4f}s"
    )


def test_numba_much_faster_than_pure_python():
    if not fast_numba.HAS_NUMBA:
        return
    g = _make_grid(80, 80, seed=21)
    arr = _as_array(g)

    t_py = _time_call(slow_py.diffuse, g, 5, warmup=0)
    t_nb = _time_call(fast_numba.diffuse, arr, 5, warmup=2)

    # Same 10x threshold as NumPy — numba should also crush pure Python.
    assert t_py > 10 * t_nb, (
        f"expected numba >= 10x faster than pure Python; "
        f"got python={t_py:.4f}s, numba={t_nb:.4f}s, ratio={t_py / max(t_nb, 1e-12):.1f}x"
    )


# ============================================================
# Edge cases
# ============================================================

def test_empty_grid_numpy():
    empty = np.zeros((0, 0), dtype=np.float64)
    out = fast_numpy.diffuse(empty, 3)
    assert out.shape == (0, 0)


def test_single_row_numpy_is_noop():
    # No interior rows -> every step is a copy.
    arr = np.array([[1.0, 2.0, 3.0, 4.0]], dtype=np.float64)
    out = fast_numpy.diffuse(arr, 5)
    assert _arrays_close(out, arr)


def test_single_column_numpy_is_noop():
    arr = np.array([[1.0], [2.0], [3.0], [4.0]], dtype=np.float64)
    out = fast_numpy.diffuse(arr, 5)
    assert _arrays_close(out, arr)


def test_three_by_three_single_interior_cell():
    # Only one cell gets updated; easy to check by hand.
    arr = np.array(
        [
            [1.0, 1.0, 1.0],
            [1.0, 0.0, 1.0],
            [1.0, 1.0, 1.0],
        ],
        dtype=np.float64,
    )
    out = fast_numpy.diffuse(arr, 1)
    assert abs(out[1, 1] - 1.0) < 1e-12
