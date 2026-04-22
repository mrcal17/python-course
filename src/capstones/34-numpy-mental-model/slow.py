"""Reference implementations — pure Python, no NumPy.

These are the "known-correct" versions your vectorized code in `fast.py`
must match. Do not modify this file. The tests import both modules and
compare their outputs.

These implementations are deliberately straightforward: nested `for`
loops and explicit Python arithmetic. They are slow on large inputs.
Your job is to rewrite each one in `fast.py` using only NumPy vector
operations — no Python-level loops over array elements.
"""
from __future__ import annotations

import math


def pairwise_distances(points_a: list[list[float]], points_b: list[list[float]]) -> list[list[float]]:
    """Return a 2D list `d` where `d[i][j]` is the Euclidean distance between
    `points_a[i]` and `points_b[j]`. Each point is a list of coordinates of
    equal length (any number of dimensions)."""
    result: list[list[float]] = []
    for pa in points_a:
        row: list[float] = []
        for pb in points_b:
            total = 0.0
            for k in range(len(pa)):
                diff = pa[k] - pb[k]
                total += diff * diff
            row.append(math.sqrt(total))
        result.append(row)
    return result


def rolling_mean(xs: list[float], window: int) -> list[float]:
    """Return a list of rolling means of `xs` with the given window size.
    Output length is `len(xs) - window + 1`. `window` is assumed >= 1 and
    <= `len(xs)`."""
    result: list[float] = []
    for i in range(len(xs) - window + 1):
        total = 0.0
        for j in range(window):
            total += xs[i + j]
        result.append(total / window)
    return result


def conv2d_valid(image: list[list[float]], kernel: list[list[float]]) -> list[list[float]]:
    """Apply a 2D convolution (really cross-correlation: no kernel flip) in
    'valid' mode — no padding. If `image` is shape (H, W) and `kernel` is
    shape (kh, kw), output is shape (H - kh + 1, W - kw + 1).

    Each output element is the sum over the kh x kw region, elementwise
    multiplied by the kernel."""
    H = len(image)
    W = len(image[0]) if H > 0 else 0
    kh = len(kernel)
    kw = len(kernel[0]) if kh > 0 else 0
    out_h = H - kh + 1
    out_w = W - kw + 1
    result: list[list[float]] = []
    for i in range(out_h):
        row: list[float] = []
        for j in range(out_w):
            total = 0.0
            for ki in range(kh):
                for kj in range(kw):
                    total += image[i + ki][j + kj] * kernel[ki][kj]
            row.append(total)
        result.append(row)
    return result


def softmax_rows(matrix: list[list[float]]) -> list[list[float]]:
    """Apply the softmax function row-wise: each output row sums to 1.0.
    Use the max-subtraction trick for numerical stability."""
    result: list[list[float]] = []
    for row in matrix:
        m = max(row)
        exps = [math.exp(x - m) for x in row]
        total = sum(exps)
        result.append([e / total for e in exps])
    return result


def one_hot(labels: list[int], num_classes: int) -> list[list[int]]:
    """Return a 2D list of shape (len(labels), num_classes) where each row is
    a one-hot encoding of the corresponding label. Labels are assumed to be
    integers in `[0, num_classes)`."""
    result: list[list[int]] = []
    for label in labels:
        row = [0] * num_classes
        row[label] = 1
        result.append(row)
    return result


def standardize_columns(matrix: list[list[float]]) -> list[list[float]]:
    """Standardize each column to have mean 0 and standard deviation 1
    (population std — divide by N, not N-1). Assumes at least 2 rows.

    If a column has zero std (constant), leave it at zero (after mean
    subtraction it's already zero)."""
    if not matrix:
        return []
    n_rows = len(matrix)
    n_cols = len(matrix[0])
    means: list[float] = []
    for j in range(n_cols):
        total = 0.0
        for i in range(n_rows):
            total += matrix[i][j]
        means.append(total / n_rows)
    stds: list[float] = []
    for j in range(n_cols):
        total = 0.0
        for i in range(n_rows):
            diff = matrix[i][j] - means[j]
            total += diff * diff
        stds.append(math.sqrt(total / n_rows))
    result: list[list[float]] = []
    for i in range(n_rows):
        row: list[float] = []
        for j in range(n_cols):
            if stds[j] == 0.0:
                row.append(0.0)
            else:
                row.append((matrix[i][j] - means[j]) / stds[j])
        result.append(row)
    return result
