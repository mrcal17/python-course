from __future__ import annotations

from typing import Callable

import torch
from torch import Tensor


class ShapeOps:
    """A library of reshape-heavy tensor operations.

    All methods are static — `ShapeOps` is a namespace, not a stateful object.
    Every operation either returns a reshaped tensor or raises `ValueError`
    with a useful message when the input shape does not match the contract.
    """

    @staticmethod
    def batch_flatten(x: Tensor) -> Tensor:
        """Flatten every axis except dim 0.

        Input:  `(B, *shape)` — any rank >= 1.
        Output: `(B, prod(shape))` — 2D.

        For a 1D input `(B,)`, returns the input unchanged (no axes to fold).
        """
        raise NotImplementedError

    @staticmethod
    def pair_with_other(a: Tensor, b: Tensor) -> Tensor:
        """Pairwise concatenation: output[i, j] = cat(a[i], b[j]).

        Input:  `a` shape `(N, D)`, `b` shape `(M, D)` — both 2D with the
                same trailing feature dim.
        Output: `(N, M, 2 * D)`.

        Raises `ValueError` if either input is not 2D or their feature
        dims differ.
        """
        raise NotImplementedError

    @staticmethod
    def windows(x: Tensor, window_size: int, stride: int) -> Tensor:
        """Sliding windows over a 1D signal (use `.unfold`).

        Input:  `(L,)` — a 1D tensor.
        Output: `(num_windows, window_size)` where
                `num_windows = (L - window_size) // stride + 1`.

        Raises `ValueError` if the input is not 1D, if `window_size < 1`,
        if `stride < 1`, or if `L < window_size`.
        """
        raise NotImplementedError

    @staticmethod
    def as_nhwc(x: Tensor) -> Tensor:
        """Convert NCHW image layout to NHWC.

        Input:  `(N, C, H, W)`.
        Output: `(N, H, W, C)`.

        Raises `ValueError` if the input is not 4D.
        """
        raise NotImplementedError

    @staticmethod
    def as_nchw(x: Tensor) -> Tensor:
        """Convert NHWC image layout to NCHW.

        Input:  `(N, H, W, C)`.
        Output: `(N, C, H, W)`.

        Raises `ValueError` if the input is not 4D.
        """
        raise NotImplementedError

    @staticmethod
    def group_channels(x: Tensor, groups: int) -> Tensor:
        """Split the channel axis of an NCHW tensor into groups.

        Input:  `(N, C, H, W)` with `C % groups == 0`.
        Output: `(N, groups, C // groups, H, W)`.

        Raises `ValueError` if the input is not 4D, if `groups < 1`, or
        if `C` is not divisible by `groups`.
        """
        raise NotImplementedError

    @staticmethod
    def flatten_temporal(x: Tensor) -> tuple[Tensor, Callable[[Tensor], Tensor]]:
        """Fold the leading (B, T) axes into (B*T) and return an unflatten callback.

        Input:  `(B, T, *rest)` — any rank >= 2.
        Output: `(flat, unflatten_fn)` where
                - `flat` has shape `(B * T, *rest)`;
                - `unflatten_fn(y)` takes any tensor whose leading axis is
                  size `B * T` and restores it to `(B, T, *y.shape[1:])`.

        Raises `ValueError` if the input has fewer than 2 axes.
        """
        raise NotImplementedError
