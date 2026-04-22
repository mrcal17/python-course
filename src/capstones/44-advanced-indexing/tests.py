from __future__ import annotations

import inspect

import torch

from starter import (
    batched_select,
    gather_logprobs,
    mask_and_mean,
    one_hot_scatter,
    pick_per_batch,
    topk_per_row,
)


# ---------- pick_per_batch ----------

def test_pick_per_batch_shape():
    x = torch.randn(4, 10, 8)
    idx = torch.tensor([0, 1, 2, 3])
    out = pick_per_batch(x, idx)
    assert out.shape == (4, 8)


def test_pick_per_batch_values():
    x = torch.arange(2 * 3 * 4).reshape(2, 3, 4).float()
    idx = torch.tensor([0, 2])
    out = pick_per_batch(x, idx)
    # row 0 pick position 0 -> [0,1,2,3]; row 1 pick position 2 -> [20,21,22,23]
    assert torch.allclose(out[0], torch.tensor([0.0, 1.0, 2.0, 3.0]))
    assert torch.allclose(out[1], torch.tensor([20.0, 21.0, 22.0, 23.0]))


def test_pick_per_batch_dtype_preserved():
    x = torch.randn(3, 5, 4, dtype=torch.float64)
    idx = torch.tensor([1, 2, 3])
    out = pick_per_batch(x, idx)
    assert out.dtype == torch.float64


def test_pick_per_batch_b_equals_one():
    x = torch.randn(1, 5, 3)
    idx = torch.tensor([2])
    out = pick_per_batch(x, idx)
    assert out.shape == (1, 3)
    assert torch.allclose(out[0], x[0, 2])


# ---------- topk_per_row ----------

def test_topk_per_row_values_sorted_descending():
    x = torch.tensor([[3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0]])
    values, indices = topk_per_row(x, k=3, dim=-1)
    assert values.shape == (1, 3)
    assert indices.shape == (1, 3)
    assert torch.allclose(values, torch.tensor([[9.0, 6.0, 5.0]]))
    assert indices.tolist() == [[5, 7, 4]]


def test_topk_per_row_multi_row():
    x = torch.tensor([[1.0, 2.0, 3.0], [30.0, 20.0, 10.0]])
    values, indices = topk_per_row(x, k=2, dim=-1)
    assert torch.allclose(values, torch.tensor([[3.0, 2.0], [30.0, 20.0]]))
    assert indices.tolist() == [[2, 1], [0, 1]]


def test_topk_per_row_dim_zero():
    x = torch.tensor([[1.0, 5.0], [2.0, 3.0], [4.0, 1.0]])
    values, indices = topk_per_row(x, k=2, dim=0)
    assert values.shape == (2, 2)
    assert indices.shape == (2, 2)
    # col 0: sorted desc = [4, 2]; col 1: sorted desc = [5, 3]
    assert torch.allclose(values, torch.tensor([[4.0, 5.0], [2.0, 3.0]]))


def test_topk_per_row_k_equals_n():
    x = torch.tensor([[3.0, 1.0, 2.0]])
    values, indices = topk_per_row(x, k=3, dim=-1)
    assert torch.allclose(values, torch.tensor([[3.0, 2.0, 1.0]]))
    assert indices.tolist() == [[0, 2, 1]]


def test_topk_per_row_does_not_call_torch_topk():
    # Read the source of topk_per_row and verify torch.topk isn't invoked directly.
    # This is a string check — bypassable but signals intent.
    src = inspect.getsource(topk_per_row)
    assert "torch.topk" not in src, "implement via torch.sort + gather, not torch.topk"
    assert ".topk(" not in src, "implement via torch.sort + gather, not x.topk(...)"


# ---------- gather_logprobs ----------

def test_gather_logprobs_shape():
    logits = torch.randn(4, 6, 10)
    labels = torch.randint(0, 10, (4, 6))
    out = gather_logprobs(logits, labels)
    assert out.shape == (4, 6)


def test_gather_logprobs_matches_manual():
    logits = torch.randn(2, 3, 5)
    labels = torch.tensor([[0, 1, 4], [2, 3, 0]])
    out = gather_logprobs(logits, labels)
    log_probs = torch.log_softmax(logits, dim=-1)
    # Manually pick: for each (b, t), grab log_probs[b, t, labels[b, t]]
    expected = torch.empty(2, 3)
    for b in range(2):
        for t in range(3):
            expected[b, t] = log_probs[b, t, labels[b, t]]
    assert torch.allclose(out, expected)


def test_gather_logprobs_values_are_log_probs():
    # All logits equal -> log-softmax is log(1/V) at every position
    logits = torch.zeros(1, 2, 4)
    labels = torch.tensor([[0, 2]])
    out = gather_logprobs(logits, labels)
    expected_value = torch.log(torch.tensor(1.0 / 4.0))
    assert torch.allclose(out, torch.full((1, 2), expected_value))


def test_gather_logprobs_uses_log_softmax_not_logits():
    # If you forget log_softmax, the returned values equal the raw logits.
    # We pick logits where raw != log_softmax to catch this.
    logits = torch.tensor([[[10.0, 0.0, 0.0]]])   # (B=1, T=1, V=3)
    labels = torch.tensor([[0]])
    out = gather_logprobs(logits, labels)
    # log_softmax[0] for these logits is close to 0 (since softmax pick the big one),
    # but the raw logit is 10.0. So output < 1.0 implies log_softmax was applied.
    assert out.item() < 1.0


# ---------- one_hot_scatter ----------

def test_one_hot_scatter_shape():
    indices = torch.tensor([0, 1, 2, 3])
    out = one_hot_scatter(indices, num_classes=5)
    assert out.shape == (4, 5)


def test_one_hot_scatter_dtype_float32():
    indices = torch.tensor([0, 1, 2])
    out = one_hot_scatter(indices, num_classes=4)
    assert out.dtype == torch.float32


def test_one_hot_scatter_values():
    indices = torch.tensor([3, 0, 2, 1])
    out = one_hot_scatter(indices, num_classes=4)
    expected = torch.tensor(
        [
            [0.0, 0.0, 0.0, 1.0],
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
        ]
    )
    assert torch.allclose(out, expected)


def test_one_hot_scatter_row_sums_are_one():
    indices = torch.randint(0, 10, (20,))
    out = one_hot_scatter(indices, num_classes=10)
    assert torch.allclose(out.sum(dim=1), torch.ones(20))


def test_one_hot_scatter_argmax_recovers_indices():
    indices = torch.tensor([5, 2, 7, 0, 9])
    out = one_hot_scatter(indices, num_classes=10)
    assert torch.equal(out.argmax(dim=1), indices)


# ---------- mask_and_mean ----------

def test_mask_and_mean_shape():
    x = torch.randn(3, 5)
    mask = torch.tensor(
        [
            [True, True, False, False, False],
            [True, False, True, False, True],
            [False, False, False, False, True],
        ]
    )
    out = mask_and_mean(x, mask)
    assert out.shape == (3,)


def test_mask_and_mean_values():
    x = torch.tensor([[1.0, 2.0, 3.0, 4.0], [10.0, 20.0, 30.0, 40.0]])
    mask = torch.tensor([[True, True, False, False], [False, True, False, True]])
    out = mask_and_mean(x, mask)
    # row 0: mean of [1, 2] = 1.5
    # row 1: mean of [20, 40] = 30.0
    assert torch.allclose(out, torch.tensor([1.5, 30.0]))


def test_mask_and_mean_all_true_row():
    x = torch.tensor([[1.0, 2.0, 3.0, 4.0]])
    mask = torch.tensor([[True, True, True, True]])
    out = mask_and_mean(x, mask)
    assert torch.allclose(out, torch.tensor([2.5]))


def test_mask_and_mean_all_false_row_returns_zero():
    x = torch.tensor([[1.0, 2.0, 3.0], [10.0, 20.0, 30.0]])
    mask = torch.tensor([[False, False, False], [True, True, True]])
    out = mask_and_mean(x, mask)
    # First row all False -> 0.0 (not nan); second row mean is 20.0
    assert not torch.isnan(out).any()
    assert torch.allclose(out, torch.tensor([0.0, 20.0]))


def test_mask_and_mean_does_not_flatten():
    # x[mask] would give a 1D tensor of length mask.sum().
    # We check that output shape matches the batch dim, NOT the flattened form.
    x = torch.ones(3, 4)
    mask = torch.zeros(3, 4, dtype=torch.bool)
    mask[0, 0] = True
    mask[1, :2] = True
    mask[2, :] = True
    out = mask_and_mean(x, mask)
    assert out.shape == (3,)
    assert torch.allclose(out, torch.tensor([1.0, 1.0, 1.0]))


# ---------- batched_select ----------

def test_batched_select_shape():
    x = torch.randn(3, 10, 4)
    idx = torch.randint(0, 10, (3, 5))
    out = batched_select(x, idx)
    assert out.shape == (3, 5, 4)


def test_batched_select_values():
    x = torch.arange(2 * 4 * 3).reshape(2, 4, 3).float()
    idx = torch.tensor([[0, 2], [1, 3]])
    out = batched_select(x, idx)
    # row 0, k=0 -> x[0, 0, :] = [0, 1, 2]
    # row 0, k=1 -> x[0, 2, :] = [6, 7, 8]
    # row 1, k=0 -> x[1, 1, :] = [15, 16, 17]
    # row 1, k=1 -> x[1, 3, :] = [21, 22, 23]
    expected = torch.tensor(
        [[[0.0, 1.0, 2.0], [6.0, 7.0, 8.0]],
         [[15.0, 16.0, 17.0], [21.0, 22.0, 23.0]]]
    )
    assert torch.allclose(out, expected)


def test_batched_select_k_zero():
    x = torch.randn(3, 5, 4)
    idx = torch.empty(3, 0, dtype=torch.long)
    out = batched_select(x, idx)
    assert out.shape == (3, 0, 4)


def test_batched_select_same_index_for_all_batches():
    x = torch.arange(2 * 3 * 2).reshape(2, 3, 2).float()
    idx = torch.tensor([[0, 2], [0, 2]])
    out = batched_select(x, idx)
    # same index pattern for both batches -> picks rows 0 and 2 from each
    assert torch.allclose(out[0], x[0, [0, 2]])
    assert torch.allclose(out[1], x[1, [0, 2]])


def test_batched_select_with_duplicates_in_idx():
    x = torch.arange(1 * 4 * 2).reshape(1, 4, 2).float()
    idx = torch.tensor([[1, 1, 1]])     # same index three times
    out = batched_select(x, idx)
    assert out.shape == (1, 3, 2)
    expected_row = x[0, 1]
    for k in range(3):
        assert torch.allclose(out[0, k], expected_row)


# ---------- Integration ----------

def test_cross_entropy_via_gather_logprobs():
    # Verify gather_logprobs composes with mean to give the same value as
    # torch's cross_entropy up to sign/reduction conventions.
    torch.manual_seed(0)
    B, T, V = 2, 3, 5
    logits = torch.randn(B, T, V)
    labels = torch.randint(0, V, (B, T))
    picked = gather_logprobs(logits, labels)
    # cross-entropy = -mean(log_prob_of_correct_class)
    ce_from_helper = -picked.mean()
    ce_from_torch = torch.nn.functional.cross_entropy(
        logits.reshape(B * T, V), labels.reshape(B * T), reduction="mean"
    )
    assert torch.allclose(ce_from_helper, ce_from_torch, atol=1e-5)
