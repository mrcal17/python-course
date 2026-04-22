# Module 34 Capstone: Vectorize the Slow Loops

## Goal

Given a file `slow.py` containing six pure-Python data-processing functions written with nested `for` loops, produce a matching `fast.py` where each function is rewritten using only NumPy vector operations. No Python-level loops. No list or dict comprehensions over array elements. No `np.vectorize` or its cousins (they're Python loops wearing a NumPy costume).

The tests check three things for each function:

1. **Correctness** — your output matches `slow.py`'s output to within `1e-8`.
2. **Performance** — your version is faster on moderate inputs. Target is 20x for compute-bound ops (rolling mean, 2D convolution, column standardization) and 5-10x for memory-bandwidth-heavy ones (pairwise distances, softmax, one-hot) where the fast path can't avoid touching every byte. A properly vectorized solution clears these bars comfortably.
3. **No Python loops** — the source of `fast.py` contains no `for` or `while` keywords, and does not call `np.vectorize`, `np.frompyfunc`, or `np.apply_along_axis`.

## Why it matters

Vectorization is the single most important skill transfer between NumPy and everything numerical downstream: PyTorch tensors, JAX arrays, CuPy on GPUs, pandas, Dask. A student who can rewrite a nested Python loop as a broadcasted NumPy expression has already internalized the shape/stride/axis mental model. The speedup follows for free — more importantly, the same code runs on a GPU the moment you swap `np` for `cp` or `torch`, and the same patterns show up in every compiled-tensor framework you'll ever meet.

This capstone is deliberately varied: distance matrices (broadcasting), rolling means (cumsum tricks), 2D convolution (stride-tricks / `sliding_window_view`), softmax (`keepdims` + numerical stability), one-hot encoding (fancy indexing), and column standardization (reductions + `keepdims` + broadcasting). Each one exercises a different corner of the mental model.

## Functions to implement

All live in `fast.py`. Each has a docstring indicating shape and a hint where non-obvious.

- `pairwise_distances(points_a, points_b)` — `(A, D)` and `(B, D)` in, `(A, B)` Euclidean distance matrix out.
- `rolling_mean(xs, window)` — 1D rolling mean, output length `len(xs) - window + 1`.
- `conv2d_valid(image, kernel)` — 2D cross-correlation, valid mode (no padding).
- `softmax_rows(matrix)` — row-wise softmax with numerical stability.
- `one_hot(labels, num_classes)` — integer labels to `(N, num_classes)` one-hot matrix.
- `standardize_columns(matrix)` — per-column zero-mean / unit-std (population std).

Do **not** modify `slow.py`. The tests import both and compare.

## Rules

- Python 3.12+, `numpy` installed (`pip install numpy`).
- No `for`, no `while`, no comprehensions over array elements.
- No `np.vectorize`, `np.frompyfunc`, `np.apply_along_axis`.
- Output shape and values must match `slow.py` to within `atol=1e-8`.
- Performance target: 5-20x speedup over `slow.py` on the test inputs (varies by function; see `tests.py`).

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (requires NumPy in the Pyodide environment).

## Hints

Try each function first. Peek only when stuck.

<details>
<summary>Hint 1 — `pairwise_distances`: the broadcasting trick</summary>

You want `d[i, j] = sqrt(sum_k (a[i, k] - b[j, k])**2)`. The inner subtraction is a 3D broadcast: `a[:, None, :]` has shape `(A, 1, D)`, `b[None, :, :]` has shape `(1, B, D)`, their difference has shape `(A, B, D)`. Square, sum over axis `-1` (the `D` axis), take sqrt. Four lines, no loops.

</details>

<details>
<summary>Hint 2 — `rolling_mean`: cumsum and subtract</summary>

The sum of `xs[i:i+window]` equals `cumsum[i+window-1] - cumsum[i-1]`, where `cumsum` is the prefix-sum array. Prepend a 0 to handle the edge case. Divide by `window`. This is `O(N)` instead of `O(N * window)`.

An alternative is `np.lib.stride_tricks.sliding_window_view(xs, window).mean(axis=-1)` — one line, no cumsum. Either works.

</details>

<details>
<summary>Hint 3 — `conv2d_valid`: `sliding_window_view` + `einsum`</summary>

`np.lib.stride_tricks.sliding_window_view(image, (kh, kw))` gives you a 4D view of shape `(out_h, out_w, kh, kw)` where each `[i, j]` slot is the kh-by-kw patch starting at `image[i, j]`. Now every output pixel is the sum of that patch elementwise-multiplied by the kernel. `np.einsum("ijkl,kl->ij", patches, kernel)` does that sum in one call. Alternatively, `(patches * kernel).sum(axis=(-2, -1))`.

</details>

<details>
<summary>Hint 4 — `softmax_rows`: `keepdims=True` is load-bearing</summary>

The idiom is:

```
m = x.max(axis=1, keepdims=True)   # shape (N, 1), broadcasts against x
e = np.exp(x - m)
return e / e.sum(axis=1, keepdims=True)
```

Without `keepdims=True`, the max and sum would have shape `(N,)` and broadcast incorrectly (as `(1, N)`, not `(N, 1)`).

</details>

<details>
<summary>Hint 5 — `one_hot`: a single indexing expression</summary>

`np.eye(num_classes, dtype=int)[labels]` is the entire function body. `np.eye(K)` is the `K x K` identity matrix; indexing it with an array of labels gathers the corresponding rows, which are exactly the one-hot vectors. Think about why — it's a nice example of fancy indexing returning a copy of the shape of the index array.

</details>

<details>
<summary>Hint 6 — `standardize_columns`: reductions + broadcasting + a mask</summary>

Mean and std along `axis=0` with `keepdims=True` give you `(1, num_cols)` arrays that broadcast against the `(N, num_cols)` input. Subtract the mean, then divide by the std — but divide safely: where `std == 0`, you want zero output, not `nan`. Use `np.where`:

```
safe_std = np.where(stds == 0, 1.0, stds)
result = (matrix - means) / safe_std
result = np.where(stds == 0, 0.0, result)
```

</details>

## Reference

See the module lecture for the mental model: `../../content/modules/34-numpy-mental-model/index.mdx` and the section files under `sections/`.
