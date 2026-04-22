"""Tests for the vectorization capstone.

Runs three kinds of checks:

1. Correctness: `fast.py` output matches `slow.py` output to 1e-8.
2. Performance: `fast.py` is at least N times faster on moderate inputs.
   The target is 20x for compute-bound ops (rolling mean, 2D conv,
   column standardization) and 5-10x for memory-heavy ops (pairwise
   distances builds a 3D intermediate; softmax and one-hot are
   bandwidth-limited). A vectorized solution easily clears these bars.
3. No Python loops: the source of `fast.py` contains no `for` keyword
   (outside of strings/comments). This is a brittle test but it enforces
   the spirit of the exercise — if you're using a Python loop, you
   haven't vectorized.
"""
from __future__ import annotations

import inspect
import re
import time

import numpy as np

import fast
import slow


# ---------- helpers ----------

def _time_it(fn, *args, repeats=3):
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(*args)
        t1 = time.perf_counter()
        best = min(best, t1 - t0)
    return best


def _source_without_comments_or_strings(module) -> str:
    src = inspect.getsource(module)
    # Strip triple-quoted strings (docstrings)
    src = re.sub(r'"""[\s\S]*?"""', '', src)
    src = re.sub(r"'''[\s\S]*?'''", '', src)
    # Strip single-line string literals (naive, but good enough — we only
    # care about not matching `for` inside them)
    src = re.sub(r'"[^"\n]*"', '""', src)
    src = re.sub(r"'[^'\n]*'", "''", src)
    # Strip comments
    src = re.sub(r'#[^\n]*', '', src)
    return src


# ---------- pairwise_distances ----------

def test_pairwise_distances_correctness_basic():
    a = [[0.0, 0.0], [3.0, 0.0]]
    b = [[0.0, 4.0], [0.0, 0.0], [3.0, 4.0]]
    expected = slow.pairwise_distances(a, b)
    got = fast.pairwise_distances(np.array(a), np.array(b))
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_pairwise_distances_correctness_random():
    rng = np.random.default_rng(0)
    a = rng.standard_normal((20, 5))
    b = rng.standard_normal((30, 5))
    expected = slow.pairwise_distances(a.tolist(), b.tolist())
    got = fast.pairwise_distances(a, b)
    assert got.shape == (20, 30)
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_pairwise_distances_correctness_1d_coords():
    # D = 1 is a valid edge case
    a = [[1.0], [2.0], [5.0]]
    b = [[0.0], [10.0]]
    expected = slow.pairwise_distances(a, b)
    got = fast.pairwise_distances(np.array(a), np.array(b))
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_pairwise_distances_performance():
    # Memory-heavy (the straightforward broadcast builds a 3D (A, B, D)
    # intermediate). The obvious vectorized form clears ~8x, and the
    # matmul-based formulation (a^2 + b^2 - 2 a.b^T) is dramatically
    # faster if the student knows that trick.
    rng = np.random.default_rng(1)
    a = rng.standard_normal((400, 30))
    b = rng.standard_normal((400, 30))
    t_slow = _time_it(slow.pairwise_distances, a.tolist(), b.tolist(), repeats=1)
    t_fast = _time_it(fast.pairwise_distances, a, b, repeats=5)
    assert t_fast * 8 < t_slow, f"fast {t_fast:.4f}s not 8x faster than slow {t_slow:.4f}s"


# ---------- rolling_mean ----------

def test_rolling_mean_correctness_basic():
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    expected = slow.rolling_mean(xs, 3)
    got = fast.rolling_mean(np.array(xs), 3)
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_rolling_mean_correctness_window_one():
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    expected = slow.rolling_mean(xs, 1)
    got = fast.rolling_mean(np.array(xs), 1)
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_rolling_mean_correctness_random():
    rng = np.random.default_rng(2)
    xs = rng.standard_normal(200)
    expected = slow.rolling_mean(xs.tolist(), 20)
    got = fast.rolling_mean(xs, 20)
    assert got.shape == (181,)
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_rolling_mean_output_length():
    xs = np.arange(100, dtype=float)
    got = fast.rolling_mean(xs, 10)
    assert got.shape == (91,)


def test_rolling_mean_performance():
    rng = np.random.default_rng(3)
    xs = rng.standard_normal(50_000)
    t_slow = _time_it(slow.rolling_mean, xs.tolist(), 50, repeats=1)
    t_fast = _time_it(fast.rolling_mean, xs, 50, repeats=5)
    assert t_fast * 20 < t_slow, f"fast {t_fast:.4f}s not 20x faster than slow {t_slow:.4f}s"


# ---------- conv2d_valid ----------

def test_conv2d_correctness_basic():
    image = [[1.0, 2.0, 3.0, 4.0],
             [5.0, 6.0, 7.0, 8.0],
             [9.0, 10.0, 11.0, 12.0]]
    kernel = [[1.0, 0.0],
              [0.0, -1.0]]
    expected = slow.conv2d_valid(image, kernel)
    got = fast.conv2d_valid(np.array(image), np.array(kernel))
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_conv2d_correctness_3x3_kernel():
    rng = np.random.default_rng(4)
    image = rng.standard_normal((10, 12))
    kernel = rng.standard_normal((3, 3))
    expected = slow.conv2d_valid(image.tolist(), kernel.tolist())
    got = fast.conv2d_valid(image, kernel)
    assert got.shape == (8, 10)
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_conv2d_correctness_square_kernel():
    image = np.ones((6, 6))
    kernel = np.ones((3, 3))
    got = fast.conv2d_valid(image, kernel)
    # Each output pixel sums 9 ones -> 9
    assert got.shape == (4, 4)
    assert np.allclose(got, 9.0, atol=1e-8)


def test_conv2d_performance():
    rng = np.random.default_rng(5)
    image = rng.standard_normal((80, 80))
    kernel = rng.standard_normal((5, 5))
    t_slow = _time_it(slow.conv2d_valid, image.tolist(), kernel.tolist(), repeats=1)
    t_fast = _time_it(fast.conv2d_valid, image, kernel, repeats=5)
    assert t_fast * 20 < t_slow, f"fast {t_fast:.4f}s not 20x faster than slow {t_slow:.4f}s"


# ---------- softmax_rows ----------

def test_softmax_correctness_basic():
    matrix = [[1.0, 2.0, 3.0], [1.0, 1.0, 1.0]]
    expected = slow.softmax_rows(matrix)
    got = fast.softmax_rows(np.array(matrix))
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_softmax_rows_sum_to_one():
    rng = np.random.default_rng(6)
    matrix = rng.standard_normal((50, 20))
    got = fast.softmax_rows(matrix)
    sums = got.sum(axis=1)
    assert np.allclose(sums, 1.0, atol=1e-8)


def test_softmax_handles_large_values():
    # If you forgot the max-subtraction trick, exp(1000) overflows to inf
    # and the result is nan.
    matrix = np.array([[1000.0, 1001.0, 1002.0]])
    got = fast.softmax_rows(matrix)
    assert np.isfinite(got).all()
    assert np.allclose(got.sum(axis=1), 1.0, atol=1e-8)


def test_softmax_correctness_random():
    rng = np.random.default_rng(7)
    matrix = rng.standard_normal((30, 10))
    expected = slow.softmax_rows(matrix.tolist())
    got = fast.softmax_rows(matrix)
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_softmax_performance():
    # Bandwidth-heavy (three passes over the matrix): 10x is a realistic target.
    rng = np.random.default_rng(8)
    matrix = rng.standard_normal((3000, 300))
    t_slow = _time_it(slow.softmax_rows, matrix.tolist(), repeats=1)
    t_fast = _time_it(fast.softmax_rows, matrix, repeats=5)
    assert t_fast * 10 < t_slow, f"fast {t_fast:.4f}s not 10x faster than slow {t_slow:.4f}s"


# ---------- one_hot ----------

def test_one_hot_correctness_basic():
    labels = [0, 2, 1, 2, 0]
    expected = slow.one_hot(labels, 3)
    got = fast.one_hot(np.array(labels), 3)
    assert np.array_equal(np.array(expected), got)


def test_one_hot_shape_and_sum():
    labels = np.array([0, 3, 7, 2, 5, 9])
    got = fast.one_hot(labels, 10)
    assert got.shape == (6, 10)
    assert (got.sum(axis=1) == 1).all()


def test_one_hot_correctness_larger():
    rng = np.random.default_rng(9)
    labels = rng.integers(0, 20, size=500)
    expected = slow.one_hot(labels.tolist(), 20)
    got = fast.one_hot(labels, 20)
    assert np.array_equal(np.array(expected), got)


def test_one_hot_performance():
    # Gather-heavy: 5x is a realistic target because both versions build an
    # N*K zero matrix — the slow version allocates many small Python lists,
    # the fast version allocates one large buffer, and on modern CPython
    # the allocation difference is smaller than the loop cost would suggest.
    rng = np.random.default_rng(10)
    labels = rng.integers(0, 200, size=100_000)
    t_slow = _time_it(slow.one_hot, labels.tolist(), 200, repeats=1)
    t_fast = _time_it(fast.one_hot, labels, 200, repeats=5)
    assert t_fast * 5 < t_slow, f"fast {t_fast:.4f}s not 5x faster than slow {t_slow:.4f}s"


# ---------- standardize_columns ----------

def test_standardize_correctness_basic():
    matrix = [[1.0, 10.0], [2.0, 20.0], [3.0, 30.0], [4.0, 40.0]]
    expected = slow.standardize_columns(matrix)
    got = fast.standardize_columns(np.array(matrix))
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_standardize_column_stats():
    rng = np.random.default_rng(11)
    matrix = rng.standard_normal((100, 5)) * 3.0 + 7.0
    got = fast.standardize_columns(matrix)
    # After standardization, column means are ~0 and population stds are ~1
    assert np.allclose(got.mean(axis=0), 0.0, atol=1e-8)
    assert np.allclose(got.std(axis=0), 1.0, atol=1e-8)


def test_standardize_constant_column_is_zero():
    matrix = np.array([[1.0, 5.0], [1.0, 10.0], [1.0, 15.0]])
    got = fast.standardize_columns(matrix)
    # First column is constant -> all zeros after standardization
    assert np.allclose(got[:, 0], 0.0, atol=1e-8)


def test_standardize_correctness_random():
    rng = np.random.default_rng(12)
    matrix = rng.standard_normal((60, 8))
    expected = slow.standardize_columns(matrix.tolist())
    got = fast.standardize_columns(matrix)
    assert np.allclose(np.array(expected), got, atol=1e-8)


def test_standardize_performance():
    rng = np.random.default_rng(13)
    matrix = rng.standard_normal((5000, 100))
    t_slow = _time_it(slow.standardize_columns, matrix.tolist(), repeats=1)
    t_fast = _time_it(fast.standardize_columns, matrix, repeats=5)
    assert t_fast * 20 < t_slow, f"fast {t_fast:.4f}s not 20x faster than slow {t_slow:.4f}s"


# ---------- no-Python-loops check ----------

def test_no_for_keyword_in_fast_module():
    """Fail if `fast.py` contains any `for` keyword outside comments/strings.

    This is a blunt instrument: it bans list/dict comprehensions too.
    That is intentional — a comprehension over array elements is a
    Python loop in disguise. Vectorize instead."""
    src = _source_without_comments_or_strings(fast)
    # Match `for` as a standalone word
    matches = re.findall(r'\bfor\b', src)
    assert not matches, (
        f"fast.py contains {len(matches)} `for` keyword(s). "
        f"Vectorize: use NumPy broadcasting / reductions / indexing instead."
    )


def test_no_np_vectorize_in_fast_module():
    """`np.vectorize`, `np.frompyfunc`, and `np.apply_along_axis` are
    Python loops wearing a NumPy costume. Ban them."""
    src = _source_without_comments_or_strings(fast)
    for banned in ("np.vectorize", "np.frompyfunc", "np.apply_along_axis"):
        assert banned not in src, f"{banned} is not allowed — it's a Python loop in disguise."


def test_no_while_loop_in_fast_module():
    src = _source_without_comments_or_strings(fast)
    assert not re.search(r'\bwhile\b', src), "while loops are also forbidden — vectorize."
