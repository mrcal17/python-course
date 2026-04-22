"""Module 41 Capstone: TensorInspector.

A small utility class for inspecting and safely converting PyTorch tensors.
See README.md for the full specification.
"""
from __future__ import annotations

from typing import Any

import torch


class TensorInspector:
    """Inspect and safely convert PyTorch tensors.

    All methods are classmethods/staticmethods — the class is a namespace,
    not a stateful object.
    """

    @staticmethod
    def inspect(t: torch.Tensor) -> dict:
        """Return a report dict describing the tensor.

        Keys: shape (tuple), dtype (torch.dtype), device (torch.device),
              contiguous (bool), requires_grad (bool), is_leaf (bool),
              size_bytes (int).
        """
        raise NotImplementedError

    @staticmethod
    def safe_to_numpy(t: torch.Tensor) -> Any:
        """Convert to a NumPy array, handling detach and device move.

        Raises a clear error only for genuinely unconvertible inputs; never
        raises the "requires grad" or "wrong device" errors directly.
        """
        raise NotImplementedError

    @staticmethod
    def safe_clone(t: torch.Tensor, requires_grad: bool | None = None) -> torch.Tensor:
        """Return a fully independent leaf clone.

        If `requires_grad is None`, preserve `t.requires_grad`.
        Otherwise, set the returned clone's flag to `requires_grad`.
        The result must be a leaf tensor with its own storage.
        """
        raise NotImplementedError

    @staticmethod
    def ensure_dtype(t: torch.Tensor, target_dtype: torch.dtype) -> torch.Tensor:
        """Return `t` itself if its dtype is already `target_dtype`,
        otherwise return a cast to `target_dtype`. Idempotent.
        """
        raise NotImplementedError

    @staticmethod
    def ensure_device(t: torch.Tensor, target_device: Any) -> torch.Tensor:
        """Return `t` itself if it is already on `target_device`,
        otherwise return the moved tensor. Idempotent.
        `target_device` accepts a str, a torch.device, or an int index.
        """
        raise NotImplementedError
