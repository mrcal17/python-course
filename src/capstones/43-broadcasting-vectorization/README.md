# Module 43 Capstone: Vectorize Me

## Goal

`slow.py` contains five reference implementations of tensor operations, written with explicit Python loops over tensor elements and slices. Your job is to produce `fast.py` with the same five function signatures, each rewritten as a single broadcast/reduce/matmul expression — no explicit Python loops over tensor axes.

The tests check three things:

1. **Correctness** — your output matches `slow.py`'s output to within `atol=1e-5`.
2. **Shape and dtype preservation** — `fast.py` returns the right shape, same dtype as the input.
3. **No explicit Python loops** — the source of `fast.py` contains no `for` or `while` keywords (outside comments and strings). The point of the exercise is to replace the loops with broadcasts and reductions; sneaking them back in defeats the point.

## Why it matters

Broadcasting and vectorization are the core idioms of tensor code. Every transformer, every convolutional network, every numerical inner loop in modern ML is built out of these five kinds of operation: broadcast-aligned arithmetic, reductions with `keepdim`, matmul for pairwise inner products, positional sinusoids, and gather. If you can write each of these five functions from scratch, you have internalized the mental model — and the same reflexes transfer directly to NumPy, JAX, and CuPy.

The functions are chosen to cover the patterns the module emphasized:

- **Pairwise distances** — the `(N, 1, D)` versus `(1, M, D)` broadcast.
- **Softmax** — reductions with `keepdim=True` plus the max-subtraction numerical-stability trick.
- **Positional encoding** — sinusoids as a double broadcast of position and frequency.
- **Attention scores** — inner products as a batched matmul with transpose.
- **Batched gather** — advanced indexing / `torch.gather` for the batched lookup.

## Functions to implement

All live in `fast.py`. Signatures and shapes:

- `pairwise_distances(a: Tensor, b: Tensor) -> Tensor` — `a` is `(N, D)`, `b` is `(M, D)`, output is `(N, M)` Euclidean distances.
- `per_token_softmax(logits: Tensor) -> Tensor` — softmax along the last axis of `logits`; supports any rank. Use max-subtraction for numerical stability.
- `positional_encoding(seq_len: int, d_model: int) -> Tensor` — the transformer sinusoidal positional encoding. Output shape `(seq_len, d_model)`, dtype `float32`.
- `attention_scores(q: Tensor, k: Tensor) -> Tensor` — `q` and `k` are both `(B, T, D)`, output is `(B, T, T)` attention scores scaled by `sqrt(D)`.
- `batched_gather(x: Tensor, idx: Tensor) -> Tensor` — `x` is `(B, N, D)`, `idx` is `(B, K)` of `int64` indices into the N-axis, output is `(B, K, D)`.

Do **not** modify `slow.py`. The tests import both and compare.

## Rules

- Python 3.12+, `torch` installed (`pip install torch`).
- No `for`, no `while` in `fast.py`. Comprehensions over tensor elements are also loops in disguise — they're banned too (the test greps for `for` as a keyword).
- Output shape, dtype, and values must match the reference in `slow.py` to `atol=1e-5`.
- Any torch op is fair game: broadcasting, `torch.matmul` / `@`, `torch.gather`, `unsqueeze`, `expand`, `view`, reductions with `keepdim`, etc.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try each function first. Peek only when stuck.

<details>
<summary>Hint 1 — pairwise_distances</summary>

The trick is to reshape `a` to `(N, 1, D)` and `b` to `(1, M, D)` with `unsqueeze` or `[:, None, :]`. Their difference broadcasts to `(N, M, D)`. Square, sum along the D axis, take sqrt.

A faster formulation exists using the identity `||a - b||^2 = ||a||^2 + ||b||^2 - 2 a.b^T`, which uses a single matmul instead of a 3-D intermediate. Either is acceptable for correctness.

</details>

<details>
<summary>Hint 2 — per_token_softmax</summary>

The idiom is:

```
m = logits.max(dim=-1, keepdim=True).values
e = (logits - m).exp()
return e / e.sum(dim=-1, keepdim=True)
```

The `keepdim=True` is what makes the broadcast work. Without it the reduced axis disappears and you get a wrong-axis divide.

`max` returns a `(values, indices)` named tuple; `.values` (or indexing with `[0]`) extracts the tensor. `logits.amax(dim=-1, keepdim=True)` returns the values directly.

</details>

<details>
<summary>Hint 3 — positional_encoding</summary>

The canonical transformer formula:

```
PE[pos, 2i]   = sin(pos / 10000^(2i / d_model))
PE[pos, 2i+1] = cos(pos / 10000^(2i / d_model))
```

Build the inner argument `pos / 10000^(2i / d_model)` by broadcasting a `(seq_len, 1)` position vector against a `(1, d_model/2)` frequency vector. Then compute sin and cos of that `(seq_len, d_model/2)` matrix, and interleave them into a `(seq_len, d_model)` tensor.

A common interleaving trick: make one `(seq_len, d_model // 2, 2)` tensor with sin in the first slot and cos in the second, then reshape to `(seq_len, d_model)`. Or fill even and odd columns separately using slice assignment — though slice assignment is an in-place op, not a broadcast per se.

The cleanest pure-broadcast version: stack sin and cos along a new axis and reshape.

</details>

<details>
<summary>Hint 4 — attention_scores</summary>

The full expression fits in one line: `(q @ k.transpose(-2, -1)) / (D ** 0.5)` where `D` is `q.shape[-1]`. The batched matmul `@` treats the leading axis as a batch and contracts the last dim of `q` against the second-to-last of `k`. The `transpose(-2, -1)` puts `k`'s feature axis in contraction position.

</details>

<details>
<summary>Hint 5 — batched_gather</summary>

Two equivalent approaches:

1. **`torch.gather`**: you need to expand `idx` to shape `(B, K, D)` so it matches the shape of `x`. Then `torch.gather(x, dim=1, index=idx_expanded)` does the batched lookup. The expansion is `idx.unsqueeze(-1).expand(-1, -1, D)`.
2. **Advanced indexing**: `torch.arange(B)[:, None]` gives a `(B, 1)` batch selector; together with `idx` it addresses `x` as `x[batch_selector, idx]`, returning `(B, K, D)`.

Both are idiomatic. `torch.gather` is more general (works for arbitrary gather axes); advanced indexing is shorter when the shapes line up like this.

</details>

## Reference

Module lecture: `../../content/modules/43-broadcasting-vectorization/index.mdx` and the section files under `sections/`.
