"""Reference implementations — loop-based.

These are the "known-correct" versions your vectorized code in `fast.py`
must match. Do not modify this file. The tests import both modules and
compare their outputs.

Each function uses explicit Python loops over tensor indices or slices.
They are deliberately slow and structurally obvious. Your job is to
rewrite each one in `fast.py` as a single broadcast / reduce / matmul
expression — no Python-level loops.

These reference implementations DO use `torch.Tensor` for inputs and
outputs (so the interface matches `fast.py`), but the actual work is
done one scalar or slice at a time."""
from __future__ import annotations

import math

import torch
from torch import Tensor


def pairwise_distances(a: Tensor, b: Tensor) -> Tensor:
    """Return an (N, M) tensor of Euclidean distances between rows of `a`
    (shape `(N, D)`) and rows of `b` (shape `(M, D)`)."""
    N, D = a.shape
    M = b.shape[0]
    out = torch.zeros(N, M, dtype=a.dtype)
    for i in range(N):
        for j in range(M):
            total = 0.0
            for k in range(D):
                diff = float(a[i, k].item()) - float(b[j, k].item())
                total += diff * diff
            out[i, j] = math.sqrt(total)
    return out


def per_token_softmax(logits: Tensor) -> Tensor:
    """Apply softmax over the last dimension. Supports arbitrary rank
    (treats everything but the last axis as 'batch'). Uses max-subtraction
    for numerical stability."""
    # Flatten all leading axes into one, compute row-wise softmax, reshape back.
    orig_shape = logits.shape
    last = orig_shape[-1]
    flat = logits.reshape(-1, last)
    N = flat.shape[0]
    out = torch.zeros_like(flat)
    for i in range(N):
        row = flat[i]
        # find max for stability
        m = float(row[0].item())
        for j in range(1, last):
            v = float(row[j].item())
            if v > m:
                m = v
        # exponentials
        exps = [0.0] * last
        total = 0.0
        for j in range(last):
            e = math.exp(float(row[j].item()) - m)
            exps[j] = e
            total += e
        # normalize
        for j in range(last):
            out[i, j] = exps[j] / total
    return out.reshape(orig_shape)


def positional_encoding(seq_len: int, d_model: int) -> Tensor:
    """Compute the sinusoidal positional encoding used in 'Attention Is
    All You Need'.

        PE[pos, 2i]   = sin(pos / 10000^(2i / d_model))
        PE[pos, 2i+1] = cos(pos / 10000^(2i / d_model))

    Returns a float32 tensor of shape `(seq_len, d_model)`. `d_model` is
    assumed even."""
    out = torch.zeros(seq_len, d_model, dtype=torch.float32)
    for pos in range(seq_len):
        for i in range(d_model // 2):
            denom = math.pow(10000.0, (2.0 * i) / d_model)
            angle = pos / denom
            out[pos, 2 * i] = math.sin(angle)
            out[pos, 2 * i + 1] = math.cos(angle)
    return out


def attention_scores(q: Tensor, k: Tensor) -> Tensor:
    """Compute scaled dot-product attention scores (pre-softmax).

    `q` and `k` are both `(B, T, D)`. Output is `(B, T, T)` where
        scores[b, i, j] = <q[b, i, :], k[b, j, :]> / sqrt(D)
    """
    B, T, D = q.shape
    out = torch.zeros(B, T, T, dtype=q.dtype)
    scale = math.sqrt(D)
    for b in range(B):
        for i in range(T):
            for j in range(T):
                total = 0.0
                for d in range(D):
                    total += float(q[b, i, d].item()) * float(k[b, j, d].item())
                out[b, i, j] = total / scale
    return out


def batched_gather(x: Tensor, idx: Tensor) -> Tensor:
    """Batched gather along the N axis.

    `x` has shape `(B, N, D)`. `idx` has shape `(B, K)` and contains
    integer indices in `[0, N)`. Output has shape `(B, K, D)` where
        out[b, k, :] = x[b, idx[b, k], :]
    """
    B, N, D = x.shape
    K = idx.shape[1]
    out = torch.zeros(B, K, D, dtype=x.dtype)
    for b in range(B):
        for ki in range(K):
            row_index = int(idx[b, ki].item())
            for d in range(D):
                out[b, ki, d] = x[b, row_index, d]
    return out
