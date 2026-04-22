# Module 45 Capstone: Clean Up a Messy Attention Block

## Goal

`messy.py` contains a correct but painful-to-read implementation of a tiny transformer-style block: multi-head self-attention, a feed-forward MLP, a layer-norm, and a global-mean-pool head. The shape gymnastics are all there — chains of `.view(...)`, `.permute(...)`, `.transpose(...)`, `.contiguous()`, and `.reshape(...)` — and every one of those chains hides what the axes mean.

Your job: write `clean.py`, which implements the same function with the same signature, producing the same outputs to numerical tolerance, using `torch.einsum` for the math and `einops.rearrange` / `einops.reduce` for the geometry. You may *not* use any of `.view(`, `.reshape(`, `.permute(`, `.transpose(` in `clean.py`. (You may still use `.unsqueeze` and `.squeeze` if you need them, but you will find you don't.)

The tests check three things:

1. **Correctness** — outputs match `messy.py` to `atol=1e-5` on fixed-seed inputs.
2. **Line count** — the source of `clean.py` has fewer than 50 non-blank non-comment lines.
3. **Banned methods** — a grep over `clean.py` finds none of `.view(`, `.reshape(`, `.permute(`, `.transpose(`.

## Why it matters

The "view / permute / contiguous / reshape" chain is the most common source of silent-shape bugs in production PyTorch code. The bug is usually easy to spot in isolation but very hard to spot in a 100-line forward pass, because the chain is load-bearing in three or four different places, and the axis names only live in variable names and comments. Rewriting such a block with `einsum` and `einops` is the single highest-value refactor you can do to make the code maintainable — and it's one of the things a reader looks at first when evaluating whether a deep learning codebase was written with care.

The exercise is deliberately sized: the messy version is about 80 lines of tensor gymnastics, and a clean version is about 30. The reduction comes almost entirely from replacing chains of shape operations with one `rearrange` each, and two matmuls with two `einsum`s.

## What `messy.py` does (and what you must reproduce)

A single function, `attention_block(x, Wq, Wk, Wv, Wo, W1, W2, ln_gamma, ln_beta, n_heads)`, taking:

- `x`: input tensor of shape `(B, N, D)` — batch of `N` tokens with `D`-dimensional embeddings.
- `Wq, Wk, Wv, Wo`: projection weights, each `(D, D)`.
- `W1`: `(D, 4*D)` — feed-forward hidden projection.
- `W2`: `(4*D, D)` — feed-forward output projection.
- `ln_gamma, ln_beta`: `(D,)` each, layer-norm scale and shift.
- `n_heads`: Python int, divides `D`.

And producing, as a single return:

- `y`: output of shape `(B, D)` — one vector per batch, produced by applying self-attention, residual, layer-norm, feed-forward (with residual), and a global mean-pool over the sequence axis.

The algorithm inside — in this order:

1. Project `x` with `Wq`, `Wk`, `Wv` (three separate matmuls, each producing `(B, N, D)`).
2. Split the `D` axis of each into `n_heads * d_head` and move heads to the front: `(B, H, N, D_head)`.
3. Compute attention scores as `Q @ K^T / sqrt(D_head)` per-head-per-batch: `(B, H, N, N)`.
4. Softmax along the last axis, then `probs @ V`: `(B, H, N, D_head)`.
5. Merge heads back and project with `Wo`: `(B, N, D)`.
6. Add residual (the original `x`), then layer-norm across the last axis with `ln_gamma` and `ln_beta`.
7. Feed-forward: `ReLU(h @ W1) @ W2`, output `(B, N, D)`.
8. Add the post-attention residual.
9. Global mean-pool across the sequence axis `N`, returning `(B, D)`.

Read `messy.py` once to confirm your understanding. Then close it and write `clean.py` from the description. Peek back only when you need to.

## Rules

- Python 3.12+.
- `torch` and `einops` installed (`pip install torch einops`).
- `clean.py` may import `torch`, `torch.nn.functional as F`, and from `einops` whichever of `rearrange`, `reduce`, `repeat` it needs.
- `clean.py` must define a function with exactly the signature:
  ```python
  def attention_block(x, Wq, Wk, Wv, Wo, W1, W2, ln_gamma, ln_beta, n_heads):
      ...
  ```
- Do **not** modify `messy.py` or `tests.py`.
- Banned method calls in `clean.py`: `.view(`, `.reshape(`, `.permute(`, `.transpose(`. A grep-style check in the tests enforces this.
- Line-count budget: `clean.py` must have fewer than 50 non-blank non-comment source lines.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try it first. Peek only when stuck.

<details>
<summary>Hint 1 — the head-split pattern</summary>

The piece that replaces the longest chain in `messy.py` is the head split. In `messy.py` it reads as a `.view(B, N, H, D_head).permute(0, 2, 1, 3).contiguous()`. In einops it's a single `rearrange` that names the input shape (including the composite `(h d)` on the last axis) and the output shape. The `h=` keyword tells einops the head count.

</details>

<details>
<summary>Hint 2 — the attention score / value matmuls</summary>

Once `q`, `k`, `v` are each `(B, H, N, D_head)`, the score computation is a contraction over `D_head`, with the other four axes preserved — which is a classic einsum pattern. The `probs @ v` step is another contraction, this time over `N` (the key dimension). Both fit as one-line `torch.einsum` calls.

</details>

<details>
<summary>Hint 3 — layer-norm without inventing anything</summary>

`F.layer_norm(x, normalized_shape, gamma, beta)` is the built-in; you do not need to rewrite its math. The `normalized_shape` argument is a tuple naming the trailing shape to normalize — for this exercise it's `(D,)`. Layer-norm isn't a shape op; there's nothing to replace here.

</details>

<details>
<summary>Hint 4 — the global mean pool</summary>

"Mean over the sequence axis" is exactly `einops.reduce(h, "b n d -> b d", "mean")`. That's one line and the axis being reduced is named. The `.mean(dim=1)` version works too, but reaching for `reduce` is more consistent with the rest of the clean version.

</details>

<details>
<summary>Hint 5 — the head-merge pattern</summary>

After attention, you have `(B, H, N, D_head)` and need to merge the heads back into `(B, N, D)` for the output projection. It's the head-split pattern with the arrow flipped — the same letters, in a different order. You do not need to pass any keyword sizes for this direction because all axes are individually known.

</details>

## Reference

Module lecture for concepts: `../../content/modules/45-einsum-einops/index.mdx` and sections under `sections/`.
