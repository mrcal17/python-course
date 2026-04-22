"""Clean re-implementation of the attention block using einsum and einops.

Target: fewer than 50 non-blank non-comment source lines.
Banned: .view(, .reshape(, .permute(, .transpose(
Allowed: torch, torch.nn.functional as F, einops (rearrange, reduce, repeat).

The signature must be identical to messy.py and the output must match to atol=1e-5.
"""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F

# TODO: from einops import rearrange, reduce


def attention_block(
    x: torch.Tensor,
    Wq: torch.Tensor,
    Wk: torch.Tensor,
    Wv: torch.Tensor,
    Wo: torch.Tensor,
    W1: torch.Tensor,
    W2: torch.Tensor,
    ln_gamma: torch.Tensor,
    ln_beta: torch.Tensor,
    n_heads: int,
) -> torch.Tensor:
    # Step 1: project x into q, k, v, each still (B, N, D).
    # Hint: x @ Wq etc., no reshape needed — matmul broadcasts over the batch/time axes.
    raise NotImplementedError

    # Step 2: split the D axis of each into heads using `rearrange`.
    # Pattern: "b n (h d) -> b h n d" with h=n_heads.

    # Step 3: attention scores via einsum.
    # Pattern: contract over D_head; output has shape (B, H, N, N). Divide by sqrt(D_head).

    # Step 4: softmax over the last axis, then weighted values via einsum.
    # Pattern: contract over the key's N axis; output has shape (B, H, N, D_head).

    # Step 5: merge heads back using `rearrange`.
    # Pattern: "b h n d -> b n (h d)".

    # Step 6: output projection (one matmul), then first residual + layer-norm.
    # F.layer_norm(h, (D,), weight=ln_gamma, bias=ln_beta).

    # Step 7: feed-forward: ReLU(h @ W1) @ W2, then second residual.

    # Step 8: global mean-pool over N using `reduce`.
    # Pattern: "b n d -> b d" with reduction "mean".
