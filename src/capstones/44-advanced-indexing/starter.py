from __future__ import annotations

import torch


def pick_per_batch(x: torch.Tensor, indices: torch.Tensor) -> torch.Tensor:
    """
    x:       shape (B, N, D)
    indices: shape (B,), values in [0, N)

    Returns: shape (B, D) — the indices[i]-th vector of the i-th batch row.
    """
    raise NotImplementedError


def topk_per_row(
    x: torch.Tensor,
    k: int,
    dim: int = -1,
) -> tuple[torch.Tensor, torch.Tensor]:
    """
    x:   any shape
    k:   number of top values per row
    dim: axis along which to pick top-k

    Returns: (values, indices), both with `dim` replaced by `k`, in descending
    order of value. Implement via torch.sort + narrow/index_select, NOT torch.topk.
    """
    raise NotImplementedError


def gather_logprobs(logits: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    """
    logits: shape (B, T, V) — unnormalized scores
    labels: shape (B, T) — integer class indices in [0, V)

    Returns: shape (B, T) — log-probability (log-softmax) of the actual label
    at each (batch, position). This is the per-token ingredient of cross-entropy.
    """
    raise NotImplementedError


def one_hot_scatter(indices: torch.Tensor, num_classes: int) -> torch.Tensor:
    """
    indices:     shape (B,), values in [0, num_classes)
    num_classes: int, the V dimension

    Returns: shape (B, num_classes), dtype float32 — one-hot encoding.
    Implement using scatter_.
    """
    raise NotImplementedError


def mask_and_mean(x: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """
    x:    shape (B, T), float dtype
    mask: shape (B, T), bool dtype (True = include)

    Returns: shape (B,) — mean of x over True positions, per row.
    For a row where the mask is all False, return 0.0 for that row (not nan).
    Do not flatten (no x[mask]).
    """
    raise NotImplementedError


def batched_select(x: torch.Tensor, idx: torch.Tensor) -> torch.Tensor:
    """
    x:   shape (B, N, D)
    idx: shape (B, K), values in [0, N)

    Returns: shape (B, K, D) — for each batch row i and each k in 0..K-1,
    out[i, k, :] = x[i, idx[i, k], :]
    """
    raise NotImplementedError
