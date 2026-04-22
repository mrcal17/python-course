# Module 42 Capstone: `ShapeOps`

## Goal

Build a small library of reshape-heavy tensor operations. Each function is a single responsibility — fold the spatial axes, permute between image layouts, slide windows over a 1D signal, group channels — but together they cover the shape-manipulation vocabulary you will use every day in PyTorch. The emphasis is on getting the shapes right and validating them; there is no model, no training loop, no math beyond the occasional concat.

## Why it matters

Almost every shape bug in a real PyTorch codebase can be phrased as "the axes were rearranged incorrectly somewhere." The code in this capstone is the kind of utility you write for your own projects all the time — `batch_flatten` for a CNN head, `group_channels` for a grouped-convolution layer, `as_nhwc`/`as_nchw` for interop with a TF-trained checkpoint, `windows` for turning a 1D signal into something a convolution can chew on. After this exercise you should be able to read a shape, predict what each of these functions does to it, and reproduce the pattern in your own code without reaching for documentation.

The tests also cover the failure modes: passing a 3D tensor to a function that expects 4D should raise a clear error, round-trips should be exact, and the shape invariants stated in each docstring should hold for every input the tests throw at you.

## Functions to implement

All in `starter.py`, on a class named `ShapeOps` (methods are all static or classmethods — no instance state). Each function has a docstring indicating shape and behavior.

- `batch_flatten(x)` — `(B, *)` in, `(B, prod(*))` out. Flattens every axis except dim 0.
- `pair_with_other(a, b)` — `a` is `(N, D)`, `b` is `(M, D)`. Output is `(N, M, 2*D)`, where entry `[i, j]` is the concatenation of `a[i]` and `b[j]` along the feature axis.
- `windows(x, window_size, stride)` — 1D sliding windows using `unfold`. Input is `(L,)`, output is `(num_windows, window_size)` where `num_windows = (L - window_size) // stride + 1`.
- `as_nhwc(x)` — `(N, C, H, W)` in, `(N, H, W, C)` out.
- `as_nchw(x)` — `(N, H, W, C)` in, `(N, C, H, W)` out.
- `group_channels(x, groups)` — `(N, C, H, W)` with `C % groups == 0`, output `(N, groups, C // groups, H, W)`.
- `flatten_temporal(x)` — `(B, T, *)` in, output `(flat, unflatten_fn)` where `flat` has shape `(B*T, *)` and `unflatten_fn(y)` restores any `(B*T, *rest)` tensor to `(B, T, *rest)`.

## Shape validation

Every function that takes a specific-rank input must raise `ValueError` with a useful message if the input rank is wrong. For example:

- `as_nhwc` on a 3D tensor should raise.
- `group_channels` should raise if `C % groups != 0`.
- `windows` should raise if `L < window_size`.

The tests check these cases — they expect `ValueError` (or a subclass), not `AssertionError` or `RuntimeError`.

## Rules

- Python 3.12+, `torch` installed (`pip install torch`).
- Standard library + PyTorch only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- No hand-written loops over tensor elements; everything must be expressible with the shape operators from this module.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it locally if Pyodide does not have PyTorch in your course-runner environment.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — `batch_flatten`: one call</summary>

`x.flatten(start_dim=1)` is the whole function. Equivalently, `x.view(x.size(0), -1)` if you want the `-1`-infers-this-dim idiom. Either works; the `flatten` version reads better.

</details>

<details>
<summary>Hint 2 — `pair_with_other`: broadcast + cat</summary>

You want output `[i, j, :]` to be `cat(a[i], b[j])`. First broadcast both inputs to the same `(N, M, D)` shape: `a_exp = a[:, None, :].expand(N, M, D)` and `b_exp = b[None, :, :].expand(N, M, D)`. Then `torch.cat([a_exp, b_exp], dim=-1)` stitches them along the feature axis into `(N, M, 2*D)`. You can also use `.unsqueeze` / `.repeat` / `.broadcast_to` — pick your favorite; they all end up at the same tensor.

</details>

<details>
<summary>Hint 3 — `windows`: use `unfold`</summary>

PyTorch tensors have a `.unfold(dim, size, step)` method that does exactly this — it returns a view of shape `(..., n_windows, size)` where `n_windows = (L - size) // step + 1`. For a 1D input, `x.unfold(0, window_size, stride)` is the whole function. No loops needed. Be careful to raise `ValueError` before calling `unfold` if `L < window_size` (otherwise `unfold` returns an empty tensor, which is technically correct but lets the error slide).

</details>

<details>
<summary>Hint 4 — `as_nhwc` and `as_nchw`: two `permute` calls</summary>

`as_nhwc`: `(N, C, H, W)` → `(N, H, W, C)` is `x.permute(0, 2, 3, 1)`. `as_nchw` is the reverse: `x.permute(0, 3, 1, 2)`. Write down the source shape, the target shape, and for each target axis write down which source axis goes there. That tuple of source indices is the `permute` argument.

</details>

<details>
<summary>Hint 5 — `group_channels`: `unflatten` on the channel axis</summary>

`(N, C, H, W)` → `(N, G, C/G, H, W)` is exactly `x.unflatten(1, (groups, -1))` — split axis 1 into `(groups, C/groups)`, letting `-1` infer the per-group channel count. Equivalently, `x.view(N, groups, C // groups, H, W)` if you want to spell it out. Don't forget to check `C % groups == 0` first and raise `ValueError` with a useful message.

</details>

<details>
<summary>Hint 6 — `flatten_temporal`: return a closure</summary>

This one is the most interesting. You capture the `B` and `T` from the input in a closure, and return a function that knows how to unflatten:

```python
B, T = x.size(0), x.size(1)
flat = x.flatten(0, 1)                 # (B*T, *)

def unflatten_fn(y):
    # y has leading axis of size B*T; restore to (B, T, *rest)
    return y.unflatten(0, (B, T))

return flat, unflatten_fn
```

The round-trip test feeds a transformed `y` (possibly with a different trailing shape than the input) back through `unflatten_fn` and expects the leading axes to be `(B, T)`. That is the exact pattern you use when an op on the flattened tensor changes the feature dim but preserves the batch axis.

</details>

## Reference

See the module lecture for concept refreshers: `../../content/modules/42-shape-manipulation/index.mdx` and the section files under `sections/`.
