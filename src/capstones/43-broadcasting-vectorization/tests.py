"""Tests for the broadcasting-vectorization capstone.

Runs three kinds of checks:

1. Correctness: `fast.py` output matches `slow.py` output to `atol=1e-5`.
2. Shape and dtype: `fast.py` returns the right shape and preserves
   input dtype where the function description says it should.
3. No explicit loops: the source of `fast.py` contains no `for` or
   `while` keyword outside comments/strings.
"""
from __future__ import annotations

import inspect
import math
import re

import pytest
import torch

import fast
import slow


# ---------- helpers ----------

def _source_without_comments_or_strings(module) -> str:
    src = inspect.getsource(module)
    # Strip triple-quoted strings (docstrings)
    src = re.sub(r'"""[\s\S]*?"""', '', src)
    src = re.sub(r"'''[\s\S]*?'''", '', src)
    # Strip single-line string literals
    src = re.sub(r'"[^"\n]*"', '""', src)
    src = re.sub(r"'[^'\n]*'", "''", src)
    # Strip comments
    src = re.sub(r'#[^\n]*', '', src)
    return src


def _close(t: torch.Tensor, r: torch.Tensor, atol: float = 1e-5) -> bool:
    return torch.allclose(t, r, atol=atol)


# ---------- pairwise_distances ----------

def test_pairwise_distances_correctness_basic():
    a = torch.tensor([[0.0, 0.0], [3.0, 0.0]])
    b = torch.tensor([[0.0, 4.0], [0.0, 0.0], [3.0, 4.0]])
    expected = slow.pairwise_distances(a, b)
    got = fast.pairwise_distances(a, b)
    assert _close(got, expected)


def test_pairwise_distances_shape():
    a = torch.randn(5, 3)
    b = torch.randn(7, 3)
    got = fast.pairwise_distances(a, b)
    assert got.shape == (5, 7)


def test_pairwise_distances_1d_coords():
    a = torch.tensor([[1.0], [2.0], [5.0]])
    b = torch.tensor([[0.0], [10.0]])
    expected = slow.pairwise_distances(a, b)
    got = fast.pairwise_distances(a, b)
    assert _close(got, expected)


def test_pairwise_distances_random():
    torch.manual_seed(0)
    a = torch.randn(10, 4)
    b = torch.randn(8, 4)
    expected = slow.pairwise_distances(a, b)
    got = fast.pairwise_distances(a, b)
    assert got.shape == (10, 8)
    assert _close(got, expected)


def test_pairwise_distances_self_zero_diagonal():
    # distance from a point to itself is 0
    a = torch.randn(6, 3)
    got = fast.pairwise_distances(a, a)
    diag = torch.diagonal(got)
    assert torch.allclose(diag, torch.zeros_like(diag), atol=1e-5)


# ---------- per_token_softmax ----------

def test_softmax_correctness_2d():
    logits = torch.tensor([[1.0, 2.0, 3.0], [1.0, 1.0, 1.0]])
    expected = slow.per_token_softmax(logits)
    got = fast.per_token_softmax(logits)
    assert _close(got, expected)


def test_softmax_rows_sum_to_one():
    torch.manual_seed(1)
    logits = torch.randn(5, 10)
    got = fast.per_token_softmax(logits)
    sums = got.sum(dim=-1)
    assert torch.allclose(sums, torch.ones_like(sums), atol=1e-5)


def test_softmax_numerical_stability():
    # exp(1000) overflows if you forgot to subtract max
    logits = torch.tensor([[1000.0, 1001.0, 1002.0]])
    got = fast.per_token_softmax(logits)
    assert torch.isfinite(got).all()
    assert torch.allclose(got.sum(dim=-1), torch.ones(1), atol=1e-5)


def test_softmax_preserves_shape_3d():
    torch.manual_seed(2)
    logits = torch.randn(4, 6, 8)
    got = fast.per_token_softmax(logits)
    assert got.shape == (4, 6, 8)
    sums = got.sum(dim=-1)
    assert torch.allclose(sums, torch.ones_like(sums), atol=1e-5)


def test_softmax_correctness_3d():
    torch.manual_seed(3)
    logits = torch.randn(2, 3, 5)
    expected = slow.per_token_softmax(logits)
    got = fast.per_token_softmax(logits)
    assert _close(got, expected)


def test_softmax_dtype_preserved():
    logits = torch.randn(3, 4, dtype=torch.float32)
    got = fast.per_token_softmax(logits)
    assert got.dtype == torch.float32


# ---------- positional_encoding ----------

def test_positional_encoding_shape():
    pe = fast.positional_encoding(10, 16)
    assert pe.shape == (10, 16)


def test_positional_encoding_dtype():
    pe = fast.positional_encoding(5, 8)
    assert pe.dtype == torch.float32


def test_positional_encoding_correctness_small():
    expected = slow.positional_encoding(6, 8)
    got = fast.positional_encoding(6, 8)
    assert _close(got, expected)


def test_positional_encoding_correctness_larger():
    expected = slow.positional_encoding(32, 64)
    got = fast.positional_encoding(32, 64)
    assert _close(got, expected)


def test_positional_encoding_first_row_is_known():
    # At pos=0 every angle is 0, so even columns are sin(0)=0 and odd
    # columns are cos(0)=1.
    pe = fast.positional_encoding(3, 8)
    row0 = pe[0]
    expected = torch.tensor([0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0])
    assert _close(row0, expected)


def test_positional_encoding_values_in_range():
    # Every entry is sin or cos, so must lie in [-1, 1].
    pe = fast.positional_encoding(20, 32)
    assert pe.min() >= -1.0 - 1e-6
    assert pe.max() <= 1.0 + 1e-6


# ---------- attention_scores ----------

def test_attention_scores_shape():
    q = torch.randn(2, 4, 8)
    k = torch.randn(2, 4, 8)
    got = fast.attention_scores(q, k)
    assert got.shape == (2, 4, 4)


def test_attention_scores_correctness_small():
    torch.manual_seed(4)
    q = torch.randn(2, 3, 4)
    k = torch.randn(2, 3, 4)
    expected = slow.attention_scores(q, k)
    got = fast.attention_scores(q, k)
    assert _close(got, expected)


def test_attention_scores_correctness_b1():
    torch.manual_seed(5)
    q = torch.randn(1, 5, 6)
    k = torch.randn(1, 5, 6)
    expected = slow.attention_scores(q, k)
    got = fast.attention_scores(q, k)
    assert _close(got, expected)


def test_attention_scores_larger():
    torch.manual_seed(6)
    q = torch.randn(3, 8, 16)
    k = torch.randn(3, 8, 16)
    expected = slow.attention_scores(q, k)
    got = fast.attention_scores(q, k)
    assert got.shape == (3, 8, 8)
    assert _close(got, expected)


def test_attention_scores_scale_factor():
    # Craft q = k = ones(B, T, D). Each dot product is D, so scaled
    # scores are D / sqrt(D) = sqrt(D) everywhere.
    B, T, D = 1, 4, 16
    q = torch.ones(B, T, D)
    k = q.clone()
    got = fast.attention_scores(q, k)
    expected = torch.full((B, T, T), math.sqrt(D))
    assert torch.allclose(got, expected, atol=1e-5)


# ---------- batched_gather ----------

def test_batched_gather_shape():
    x = torch.randn(4, 10, 6)
    idx = torch.randint(0, 10, (4, 3))
    got = fast.batched_gather(x, idx)
    assert got.shape == (4, 3, 6)


def test_batched_gather_correctness_small():
    torch.manual_seed(7)
    x = torch.randn(2, 5, 3)
    idx = torch.tensor([[0, 2, 4], [3, 1, 0]])
    expected = slow.batched_gather(x, idx)
    got = fast.batched_gather(x, idx)
    assert _close(got, expected)


def test_batched_gather_dtype_preserved():
    x = torch.randn(2, 4, 3, dtype=torch.float32)
    idx = torch.tensor([[0, 1], [2, 3]])
    got = fast.batched_gather(x, idx)
    assert got.dtype == torch.float32


def test_batched_gather_correctness_random():
    torch.manual_seed(8)
    B, N, D, K = 3, 8, 5, 4
    x = torch.randn(B, N, D)
    idx = torch.randint(0, N, (B, K))
    expected = slow.batched_gather(x, idx)
    got = fast.batched_gather(x, idx)
    assert _close(got, expected)


def test_batched_gather_identity_indices():
    # idx[b, k] = k picks the first K rows of x[b]
    B, N, D, K = 2, 6, 4, 3
    x = torch.randn(B, N, D)
    idx = torch.arange(K).unsqueeze(0).expand(B, K)
    got = fast.batched_gather(x, idx)
    assert _close(got, x[:, :K, :])


def test_batched_gather_K_larger_than_N():
    # You can repeat indices; K can exceed N.
    x = torch.randn(2, 3, 4)
    idx = torch.tensor([[0, 0, 0, 1, 2], [2, 2, 1, 0, 0]])
    expected = slow.batched_gather(x, idx)
    got = fast.batched_gather(x, idx)
    assert got.shape == (2, 5, 4)
    assert _close(got, expected)


# ---------- no-loops check ----------

def test_no_for_keyword_in_fast_module():
    """Fail if `fast.py` contains any `for` keyword outside comments/strings."""
    src = _source_without_comments_or_strings(fast)
    matches = re.findall(r'\bfor\b', src)
    assert not matches, (
        f"fast.py contains {len(matches)} `for` keyword(s). "
        f"Vectorize: use broadcasting / reductions / matmul / gather instead."
    )


def test_no_while_keyword_in_fast_module():
    src = _source_without_comments_or_strings(fast)
    assert not re.search(r'\bwhile\b', src), "while loops are forbidden — vectorize."


def test_no_list_comprehension_in_fast_module():
    """List comprehensions over tensor elements are loops in disguise.
    This is a heuristic: we look for the `for ... in` pattern anywhere."""
    src = _source_without_comments_or_strings(fast)
    assert not re.search(r'\bfor\b', src), (
        "No `for` keyword at all — that includes list/dict/gen comprehensions. "
        "Vectorize instead."
    )
