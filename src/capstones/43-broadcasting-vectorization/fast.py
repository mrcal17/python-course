"""Your job: implement each of these using broadcasting, reductions,
matmul, and gather — no explicit Python loops over tensor axes.

Rules:
- Accept and return `torch.Tensor` with the shapes described in each docstring.
- NO Python `for` loops over tensor elements or axes. The tests inspect
  this file's source and reject any `for` or `while` keyword.
- NO list or dict comprehensions over tensor elements either.
- Output shapes, dtypes, and values must match the reference in
  `slow.py` to within `atol=1e-5`.

Allowed: any tensor op — broadcasting, reductions with `keepdim`,
`torch.matmul` / `@`, `torch.gather`, `unsqueeze`, `expand`, `view`,
`reshape`, `transpose`, advanced indexing, `torch.arange`, etc.
"""
from __future__ import annotations

import torch
from torch import Tensor


def pairwise_distances(a: Tensor, b: Tensor) -> Tensor:
    """Return an `(N, M)` tensor of Euclidean distances between rows of
    `a` (shape `(N, D)`) and rows of `b` (shape `(M, D)`).

    Hint: broadcast `a[:, None, :]` (shape `(N, 1, D)`) against
    `b[None, :, :]` (shape `(1, M, D)`), square, sum over the D axis,
    take sqrt."""
    raise NotImplementedError


def per_token_softmax(logits: Tensor) -> Tensor:
    """Softmax along the last axis. Supports any rank. Use the
    max-subtraction trick for numerical stability; `keepdim=True` on
    the reductions is what makes the broadcast land on the right axis."""
    raise NotImplementedError


def positional_encoding(seq_len: int, d_model: int) -> Tensor:
    """Transformer sinusoidal positional encoding.

        PE[pos, 2i]   = sin(pos / 10000^(2i / d_model))
        PE[pos, 2i+1] = cos(pos / 10000^(2i / d_model))

    Returns a float32 tensor of shape `(seq_len, d_model)`. `d_model` is
    assumed even.

    Hint: build a `(seq_len, 1)` position vector and a `(1, d_model // 2)`
    frequency vector, broadcast to get `(seq_len, d_model // 2)` angles,
    take sin and cos, and interleave into `(seq_len, d_model)`."""
    raise NotImplementedError


def attention_scores(q: Tensor, k: Tensor) -> Tensor:
    """Scaled dot-product attention scores.

    `q` and `k` are both `(B, T, D)`. Output is `(B, T, T)` scaled by
    `sqrt(D)`. Hint: batched matmul with `k.transpose(-2, -1)`."""
    raise NotImplementedError


def batched_gather(x: Tensor, idx: Tensor) -> Tensor:
    """Batched gather along the N axis.

    `x` has shape `(B, N, D)`. `idx` has shape `(B, K)` and is int64.
    Output has shape `(B, K, D)` where `out[b, k, :] = x[b, idx[b, k], :]`.

    Two idiomatic paths: `torch.gather` (expand `idx` to `(B, K, D)` and
    gather along `dim=1`), or advanced indexing with `torch.arange(B)[:, None]`
    as the batch selector."""
    raise NotImplementedError
