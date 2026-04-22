from __future__ import annotations

from typing import Any, Callable

import torch
from torch import Tensor, nn


def safe_log(metric: Tensor) -> float:
    """Extract a plain Python float from a (scalar) tensor without retaining any graph.

    Must work on any device and return a value with no reference to the input
    tensor's autograd graph.
    """
    raise NotImplementedError


def safe_batch_log(metrics: dict[str, Tensor]) -> dict[str, float]:
    """Apply `safe_log` to every value in `metrics` and return a new dict of floats."""
    raise NotImplementedError


def freeze_params(module: nn.Module) -> Callable[[], None]:
    """Set `requires_grad=False` on every parameter of `module`.

    Returns a zero-argument callback that restores the ORIGINAL `requires_grad`
    state of each parameter (including parameters that were already frozen).
    Does NOT wrap the module in `torch.no_grad()` — callers can still do forward
    passes and gradient flow on tensors they create outside this module.
    """
    raise NotImplementedError


def ema_update(ema: Tensor, new: Tensor, decay: float) -> Tensor:
    """Return `decay * ema + (1 - decay) * new` without building an autograd graph.

    The returned tensor must have `grad_fn is None` even when `new.requires_grad`
    is True. Does not mutate `ema` in place.
    """
    raise NotImplementedError


def grad_checkpoint(fn: Callable[..., Any], *args: Any) -> Any:
    """Call `fn(*args)` with gradient checkpointing (use_reentrant=False).

    The wrapped call must be differentiable end-to-end when any input has
    `requires_grad=True`.
    """
    raise NotImplementedError


def assert_shape(x: Tensor, expected_shape: tuple[int, ...]) -> None:
    """Raise ValueError with a clear message if `x.shape` does not match `expected_shape`.

    Error message must contain both the expected and actual shapes as tuples.
    Returns None on match.
    """
    raise NotImplementedError


class watch_memory:
    """Context manager recording peak CUDA memory within the block.

    On CPU-only machines (torch.cuda.is_available() is False), the manager is a
    no-op but still works as a `with` block. After __exit__, `self.peak_bytes`
    is the high-water mark in bytes (0 on CPU-only).
    """

    def __init__(self, label: str) -> None:
        self.label: str = label
        self.peak_bytes: int = 0

    def __enter__(self) -> "watch_memory":
        raise NotImplementedError

    def __exit__(self, exc_type, exc, tb) -> bool:
        raise NotImplementedError
