"""Reference implementation of the attention block using only view/permute/
transpose/reshape/matmul. Correct but hard to read — that's the point.

You must NOT modify this file. `clean.py` must match its output to atol=1e-5.
"""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F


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
    """Tiny transformer block.

    Shapes
    ------
    x         : (B, N, D)
    Wq, Wk    : (D, D)
    Wv, Wo    : (D, D)
    W1        : (D, 4D)
    W2        : (4D, D)
    ln_gamma  : (D,)
    ln_beta   : (D,)
    n_heads   : int, must divide D

    Returns
    -------
    (B, D)  — after self-attention, residual, layer-norm, feed-forward,
             residual again, and a global mean-pool over N.
    """
    B, N, D = x.shape
    H = n_heads
    D_head = D // H

    # ---- QKV projections (B, N, D) x (D, D) -> (B, N, D) ----
    # Flatten batch/time into a 2D matmul, then unflatten.
    x_flat = x.reshape(B * N, D)
    q_flat = x_flat @ Wq
    k_flat = x_flat @ Wk
    v_flat = x_flat @ Wv
    q = q_flat.reshape(B, N, D)
    k = k_flat.reshape(B, N, D)
    v = v_flat.reshape(B, N, D)

    # ---- Split into heads: (B, N, D) -> (B, H, N, D_head) ----
    q = q.view(B, N, H, D_head).permute(0, 2, 1, 3).contiguous()
    k = k.view(B, N, H, D_head).permute(0, 2, 1, 3).contiguous()
    v = v.view(B, N, H, D_head).permute(0, 2, 1, 3).contiguous()

    # ---- Attention scores: (B, H, N, N) ----
    # We want scores[b, h, i, j] = sum_d q[b, h, i, d] * k[b, h, j, d]
    # so transpose the last two of k and bmm.
    k_t = k.transpose(-1, -2)  # (B, H, D_head, N)
    # Flatten (B, H) so we can use bmm.
    q_bh = q.reshape(B * H, N, D_head)
    k_bh_t = k_t.reshape(B * H, D_head, N)
    scores_bh = torch.bmm(q_bh, k_bh_t)            # (B*H, N, N)
    scores = scores_bh.reshape(B, H, N, N) / math.sqrt(D_head)

    # ---- Softmax over the last axis ----
    probs = F.softmax(scores, dim=-1)              # (B, H, N, N)

    # ---- Weighted values: (B, H, N, N) @ (B, H, N, D_head) -> (B, H, N, D_head) ----
    probs_bh = probs.reshape(B * H, N, N)
    v_bh = v.reshape(B * H, N, D_head)
    out_bh = torch.bmm(probs_bh, v_bh)             # (B*H, N, D_head)
    out = out_bh.reshape(B, H, N, D_head)

    # ---- Merge heads back: (B, H, N, D_head) -> (B, N, D) ----
    out = out.permute(0, 2, 1, 3).contiguous().view(B, N, D)

    # ---- Output projection ----
    out_flat = out.reshape(B * N, D)
    proj_flat = out_flat @ Wo
    attn_out = proj_flat.reshape(B, N, D)

    # ---- First residual + layer-norm ----
    h = x + attn_out
    h = F.layer_norm(h, (D,), weight=ln_gamma, bias=ln_beta)

    # ---- Feed-forward: (B, N, D) -> (B, N, 4D) -> (B, N, D) ----
    h_flat = h.reshape(B * N, D)
    hidden_flat = F.relu(h_flat @ W1)              # (B*N, 4D)
    ff_flat = hidden_flat @ W2                     # (B*N, D)
    ff = ff_flat.reshape(B, N, D)

    # ---- Second residual ----
    h2 = h + ff                                    # (B, N, D)

    # ---- Global mean-pool over N ----
    pooled = h2.mean(dim=1)                        # (B, D)
    return pooled
