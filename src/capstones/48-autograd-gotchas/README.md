# Module 48 Capstone: `grad_safe`

## Goal

Build `grad_safe` — a small utility library for graph-safe data handling in PyTorch training loops. Each utility handles one of the autograd pitfalls from the module: scalar logging that doesn't retain graphs, freezing parameters reversibly, EMA updates that don't build a graph, gradient checkpointing for memory savings, runtime shape checks with clear errors, and a CUDA memory watchdog context manager.

By the end of this exercise you will have written exactly the utilities you would reach for when wiring a real training loop — the ones that usually get reinvented badly in every codebase.

## Why it matters

Every production training loop contains these utilities, and most of them are subtly wrong. Loss-logging code that stores tensors instead of floats. Freeze/unfreeze logic that overwrites the wrong flags. EMA updates that accidentally build a graph. Shape assertions with unhelpful error messages. A clean `grad_safe` module makes the safe pattern the *easy* pattern: `safe_log(loss)` is shorter to type than `loss.detach().cpu().item()`, so students write the safe version by default. The lessons here — detach before storing, snapshot before mutating, break the graph at step boundaries — are what make the difference between a training run that finishes and one that OOMs at step 437.

## Functions and classes to implement

All live in `starter.py`. Import `torch` and `torch.nn`. The test file expects the following names and signatures.

- `safe_log(metric: Tensor) -> float` — returns a plain Python `float`. Must not retain any graph. Handles tensors on any device. For a scalar (zero-dim) tensor, equivalent to `metric.detach().cpu().item()`.

- `safe_batch_log(metrics: dict[str, Tensor]) -> dict[str, float]` — vectorized version: applies `safe_log` to each value in the dict and returns a new dict with the same keys.

- `freeze_params(module: nn.Module) -> Callable[[], None]` — sets `requires_grad=False` on every parameter of `module` and returns a zero-argument callback that restores the *original* `requires_grad` state of each parameter exactly (including parameters that were already frozen before the call). Does NOT wrap the module in `no_grad`.

- `ema_update(ema: Tensor, new: Tensor, decay: float) -> Tensor` — exponential moving average update: `ema_out = decay * ema + (1 - decay) * new`. The returned tensor must not build a graph (no `grad_fn`), regardless of whether `new.requires_grad` is `True`. Does not mutate `ema` in place; returns a new tensor.

- `grad_checkpoint(fn, *args)` — wrapper around `torch.utils.checkpoint.checkpoint` that calls `fn(*args)` with gradient checkpointing. Use `use_reentrant=False` (the modern default). The wrapped call should be differentiable end-to-end when any input has `requires_grad=True`.

- `assert_shape(x: Tensor, expected_shape: tuple[int, ...]) -> None` — runtime shape check. Raises `ValueError` (not `AssertionError`) with a message that contains both the expected and actual shapes as tuples when they do not match. Returns `None` on match.

- `watch_memory(label: str)` — context manager. On CUDA: at `__enter__`, call `torch.cuda.reset_peak_memory_stats()`; on `__exit__`, read `torch.cuda.max_memory_allocated()` and store it. On CPU-only (`torch.cuda.is_available() is False`), the context manager is a no-op — it still works as a `with` block but records nothing. Must expose the peak byte count via an attribute `peak_bytes` after `__exit__` (value `0` on CPU-only).

## Rules

- Python 3.12+, `torch` installed (`pip install torch`).
- All tests in `tests.py` must pass, both on CPU-only machines and on machines with CUDA.
- Graph-safety tests verify by checking `x.grad_fn is None` on outputs that should not be in a graph.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try each utility first. Peek only when stuck.

<details>
<summary>Hint 1 — `safe_log` is one line</summary>

`return metric.detach().cpu().item()`. The order matters only for efficiency (`.detach()` first avoids any graph overhead on the `.cpu()` op, `.cpu()` before `.item()` ensures the CUDA sync happens in one place). `.item()` already requires a scalar; if the tensor is non-scalar you may want `metric.detach().cpu().tolist()` instead, but the spec here asks for a `float`.

</details>

<details>
<summary>Hint 2 — `freeze_params` must snapshot before mutating</summary>

Capture the old flag of *every* parameter into a list or dict *before* setting anything to `False`. Otherwise the callback cannot distinguish "was trainable and we froze it" from "was already frozen and we froze it again." Pseudocode:

```
old = [(p, p.requires_grad) for p in module.parameters()]
for p in module.parameters():
    p.requires_grad = False
def restore():
    for p, was in old:
        p.requires_grad = was
return restore
```

</details>

<details>
<summary>Hint 3 — `ema_update` must not build a graph</summary>

Wrap the arithmetic in `torch.no_grad()` (or equivalently, detach `new` first). Inside the block, `decay * ema + (1 - decay) * new` returns a tensor with no `grad_fn`. The test checks `ema_out.grad_fn is None` even when `new.requires_grad is True`.

</details>

<details>
<summary>Hint 4 — `grad_checkpoint` signature</summary>

```
from torch.utils.checkpoint import checkpoint
def grad_checkpoint(fn, *args):
    return checkpoint(fn, *args, use_reentrant=False)
```

That's it. The real work is done by `torch.utils.checkpoint.checkpoint`; your wrapper just exists to standardize the `use_reentrant=False` choice and to give students one place to swap in a different strategy later.

</details>

<details>
<summary>Hint 5 — `assert_shape` message format</summary>

```
if tuple(x.shape) != tuple(expected_shape):
    raise ValueError(f"expected shape {tuple(expected_shape)}, got {tuple(x.shape)}")
```

Cast both to tuples before comparing so `torch.Size([2, 3])` and `(2, 3)` compare equal. Embed both in the message — `expected` first, `got` second — so the error tells the reader exactly where they are wrong.

</details>

<details>
<summary>Hint 6 — `watch_memory` as a class context manager</summary>

```
class watch_memory:
    def __init__(self, label):
        self.label = label
        self.peak_bytes = 0
    def __enter__(self):
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        return self
    def __exit__(self, *exc):
        if torch.cuda.is_available():
            self.peak_bytes = torch.cuda.max_memory_allocated()
        return False
```

The tests only require that the `with watch_memory("x") as w:` form works and that `w.peak_bytes` is accessible afterward.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
