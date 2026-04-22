# Module 44 Capstone: Classification Helpers

## Goal

Build a small library of tensor-indexing helpers — the kind of utilities you'd find in the guts of a training loop. Each function uses exactly one of the advanced-indexing tools from the module, and the collection together covers fancy indexing, boolean masks, `gather`, `scatter_`, and batched variants. By the end, you'll have written the ingredients of a cross-entropy loss, a beam-search step, a per-token mean, and a one-hot encoder, without ever calling a function that does the whole thing for you.

## Why it matters

Real PyTorch code is almost never a single call to a monolithic op. It's a sequence of shape-transforming indexing steps. The operations in this capstone are the ones that show up again and again: "pick the correct-class logit per sample" is `gather_logprobs`, "one-hot for a loss target" is `one_hot_scatter`, "pool over valid positions" is `mask_and_mean`, "pick K tokens per sample" is `batched_select`. If you can write these cleanly from scratch, you can read any transformer forward pass.

## Required functions

Implement each in `starter.py`. All functions take and return `torch.Tensor`s.

- `pick_per_batch(x, indices)` — `x` has shape `(B, N, D)`, `indices` has shape `(B,)`. Return shape `(B, D)`: the `indices[i]`-th vector of each batch row.
- `topk_per_row(x, k, dim=-1)` — return `(values, indices)` both with `dim` replaced by `k`. Do **not** call `torch.topk` — implement it via `torch.sort` + gather, so the test can confirm you understand the underlying ops.
- `gather_logprobs(logits, labels)` — `logits` has shape `(B, T, V)`, `labels` has shape `(B, T)`. Return shape `(B, T)`: the log-probability of the actual label at each position. Apply log-softmax along the vocabulary axis, then gather.
- `one_hot_scatter(indices, num_classes)` — `indices` has shape `(B,)` with integer values in `[0, num_classes)`. Return shape `(B, num_classes)` one-hot using `scatter_`. The output dtype should be `float32`.
- `mask_and_mean(x, mask)` — mean of `x` over entries where `mask` is `True`, per row. `x` has shape `(B, T)`, `mask` has shape `(B, T)` and `bool` dtype. Return shape `(B,)`. Handle all-masked rows (return `0.0` for that row rather than `nan`).
- `batched_select(x, idx)` — `x` has shape `(B, N, D)`, `idx` has shape `(B, K)` with integer values in `[0, N)`. Return shape `(B, K, D)`: the `K` selected vectors per batch row.

## Rules

- Python 3.12+.
- `pip install torch` (CPU is fine).
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- Do not use `torch.topk` (the test will check you didn't).
- Do not use explicit Python loops over the batch dimension for `pick_per_batch`, `gather_logprobs`, or `batched_select` (the whole point is to vectorize).

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — `pick_per_batch`: the idiom is a pair of 1D integer arrays</summary>

You have a batch axis and you want to pair each batch row with its own selected `N`-position. Two integer arrays of the same length pair up elementwise — so `x[batch_range, indices]` where `batch_range = torch.arange(B)`. The `D` axis comes along via the slicing rules.

</details>

<details>
<summary>Hint 2 — `topk_per_row`: sort, then pick the first k</summary>

`torch.sort(x, dim=dim, descending=True)` returns sorted values and the indices that sorted them. Take the first `k` along `dim` of both — that gives you the top-k values directly. For the indices, you want the *original* positions, which `sort` already returns. Slicing along a specific `dim` of a tensor with arbitrary rank is awkward — consider `torch.narrow(t, dim, 0, k)` or `t.index_select(dim, torch.arange(k))`.

</details>

<details>
<summary>Hint 3 — `gather_logprobs`: the unsqueeze pattern</summary>

`logits` is 3D, `labels` is 2D. To use `gather` you need them at the same rank. `labels.unsqueeze(-1)` gives shape `(B, T, 1)`, which is the right shape for gathering along `dim=2`. After the gather, `squeeze(-1)` to get back to `(B, T)`. Don't forget the log-softmax *before* the gather — the gather just picks from whatever you feed it.

</details>

<details>
<summary>Hint 4 — `one_hot_scatter`: zeros + scatter_</summary>

Start with `torch.zeros(B, num_classes, dtype=torch.float32)`. `scatter_`'s index must have the same rank as the destination (2D), so `indices.unsqueeze(1)` gives shape `(B, 1)`. The source value is the scalar `1.0` (or a `(B, 1)` tensor of ones). Scatter along `dim=1`.

</details>

<details>
<summary>Hint 5 — `mask_and_mean`: multiply, sum, divide, clamp</summary>

Don't use boolean indexing — it flattens and loses the batch structure. Instead: cast the mask to `x`'s dtype and multiply. That zeros out masked positions. Sum along the row axis. Divide by the mask's per-row count — but clamp the count to a minimum of 1 first to avoid division-by-zero on all-masked rows. When the mask is all-False and the sum is 0, 0/1 is 0, which is what the problem asks for.

</details>

<details>
<summary>Hint 6 — `batched_select`: gather with expand</summary>

You're gathering along the `N` axis, so `dim=1`. The index needs to have the same rank as `x` (3D), same shape on axes 0 and 2, and length `K` on axis 1. So `idx.unsqueeze(-1)` gives `(B, K, 1)`, then `expand(-1, -1, D)` broadcasts the third dim up to `D`. Gather along `dim=1` and you're done. (`expand` is free — it doesn't copy memory; gather does the actual copy.)

</details>

## Reference

See the lecture sections for concept refreshers: `../../content/modules/44-advanced-indexing/sections/`.
