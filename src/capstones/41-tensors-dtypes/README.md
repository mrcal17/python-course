# Module 41 Capstone: `TensorInspector`

## Goal

Build `TensorInspector`, a small utility class that inspects PyTorch tensors and safely converts them. The class packages the habits every PyTorch user eventually hard-codes into their own helpers: report the layout, dtype, device, and grad properties of a tensor; convert to NumPy safely; make idempotent dtype and device moves; and produce a fully independent copy that is or is not in the autograd graph as requested.

By the end you'll have a class that sits at the boundary between "a tensor I just received" and "a tensor I know the shape, dtype, device, and grad status of" — with no surprises. All the edge cases (non-contiguous via transpose, `requires_grad=True`, non-leaf, CUDA, already-target-dtype) are covered by the tests.

## Why it matters

Every nontrivial PyTorch project ends up with a file called something like `tensor_utils.py` containing exactly these functions. Writing it yourself forces you to internalize which conversions require `.detach()`, which ones are zero-copy vs copy, when `.to(device)` is a no-op vs a bus transfer, and why `.clone()` and `.detach().clone()` are not the same. These are the reflexes that separate "a tensor came out wrong" debugging from "I know exactly what this tensor is" engineering.

## Class to implement

All in `starter.py`. Do not change the signatures; the tests import by name.

- `TensorInspector.inspect(t: torch.Tensor) -> dict` — returns a dict with keys `shape`, `dtype`, `device`, `contiguous`, `requires_grad`, `is_leaf`, `size_bytes`. Shapes as tuples. Dtypes as `torch.dtype` objects. Devices as `torch.device` objects. `size_bytes` as the buffer size of the underlying storage (not just `numel() * element_size()` — use `t.untyped_storage().nbytes()` or the equivalent so that non-contiguous views of a bigger tensor still report the storage size correctly; either convention is fine as long as you pick one and your tests agree).

- `TensorInspector.safe_to_numpy(t: torch.Tensor) -> np.ndarray` — detach and move to CPU if needed, then `.numpy()`. If the tensor is on a non-CPU device and also requires grad, detach first, then move, then convert. Must not raise on any valid input.

- `TensorInspector.safe_clone(t: torch.Tensor, requires_grad=None) -> torch.Tensor` — returns a fully independent copy (new buffer). If `requires_grad is None`, preserve the input's `requires_grad` flag. If `requires_grad is True` or `False`, set the returned clone's flag accordingly (regardless of input). The clone must be a leaf tensor in all cases (mutating it, or calling `.backward()` through it, must not affect the input).

- `TensorInspector.ensure_dtype(t: torch.Tensor, target_dtype: torch.dtype) -> torch.Tensor` — returns `t` unchanged (same object) if `t.dtype == target_dtype`; otherwise returns a cast to `target_dtype`. Idempotent: calling it twice with the same target is the same as calling it once.

- `TensorInspector.ensure_device(t: torch.Tensor, target_device) -> torch.Tensor` — same idempotence rule for device. Accepts a `torch.device`, a string (`"cpu"`, `"cuda"`), or a `torch.device` index. Returns the same object if already on the target device; otherwise returns the moved tensor.

All methods are classmethods or staticmethods — the class is a namespace, not a stateful object. (Either works; the tests don't care which you pick as long as `TensorInspector.inspect(...)` works.)

## Rules

- Python 3.12+, PyTorch ≥ 2.0 (`pip install torch`).
- Standard library + PyTorch + NumPy only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Note: the tests are device-aware. Tests that need CUDA skip cleanly when CUDA is not available (most of the suite runs on CPU).

## Hints

Try it first. Peek only when stuck.

<details>
<summary>Hint 1 — `inspect` and the `size_bytes` field</summary>

`t.numel() * t.element_size()` gives you the logical size (elements actually covered by the shape). `t.untyped_storage().nbytes()` gives you the actual underlying buffer size, which can be larger for a view of a bigger tensor. Either is defensible; pick one and document it. The tests check that `size_bytes` is a nonnegative int and that it's `numel * element_size` for a fresh contiguous tensor, so the logical-size convention is the simpler choice.

</details>

<details>
<summary>Hint 2 — `safe_to_numpy` and the order of operations</summary>

The canonical idiom is `t.detach().cpu().numpy()`. Detach is cheap (just a metadata op), then CPU is a copy if needed and a no-op otherwise, then numpy is zero-copy. The order matters a little — detaching first means `cpu()` doesn't have to preserve graph state; doing them in the opposite order also works but is slightly more wasteful.

</details>

<details>
<summary>Hint 3 — `safe_clone` and `requires_grad=None`</summary>

For the preserve case (`requires_grad is None`), `.clone()` already preserves grad-tracking — but to guarantee a leaf, you want `.detach().clone()` and then manually set `.requires_grad_(preserved)` if needed. For `requires_grad=False`, `.detach().clone()` gives you a grad-free leaf. For `requires_grad=True`, start from the grad-free leaf and flip the flag on. The trick is that the result must always be a leaf — which `.clone()` alone (without `.detach()`) does not guarantee if the input was grad-tracking.

</details>

<details>
<summary>Hint 4 — idempotence in `ensure_dtype` and `ensure_device`</summary>

`t.to(dtype)` returns `t` itself when the dtype already matches — that's PyTorch's own idempotence rule. Same for `t.to(device)`. You can rely on this and just call `.to(...)`. The tests check object identity (`result is t`) in the no-op case, so a naive implementation that always copies will fail. A defensive version that checks first also works: `return t if t.dtype == target_dtype else t.to(target_dtype)`.

</details>

<details>
<summary>Hint 5 — why `device` comparison is fiddly</summary>

`torch.device("cuda")` and `torch.device("cuda:0")` compare equal only if the index is set. Passing a string `"cuda"` to `.to()` usually resolves to `cuda:0` on a single-GPU machine, but the direct equality check `t.device == torch.device("cuda")` can be `False` even when the tensor is on CUDA, because the tensor's device has an explicit index. Use `.to()` and let PyTorch handle the comparison — `.to(target)` correctly returns `self` when already on the target.

</details>

## Reference

See the module lecture for the mental model: `../../content/modules/41-tensors-dtypes/index.mdx` and the section files under `sections/`.
