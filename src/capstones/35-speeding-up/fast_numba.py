"""
numba-jitted 2D diffusion step.

Your task: implement `diffuse` using `@numba.njit` so it produces the same
result as `slow_py.diffuse` (within tolerance) and runs at roughly NumPy
speed or faster. Unlike the NumPy version, you are allowed — and encouraged —
to keep the natural nested `for` loops; `@njit` will compile them to native
code.

If numba is not installed in the current environment, `HAS_NUMBA` is `False`
and `diffuse` raises a clear `ImportError`. The tests detect this flag and
skip numba-specific speed tests rather than failing.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

try:
    import numba  # type: ignore

    HAS_NUMBA = True
except ImportError:  # pragma: no cover
    HAS_NUMBA = False


if HAS_NUMBA:

    @numba.njit(cache=True)
    def diffuse(grid: NDArray[np.float64], n_steps: int) -> NDArray[np.float64]:
        raise NotImplementedError

else:  # pragma: no cover

    def diffuse(grid: NDArray[np.float64], n_steps: int) -> NDArray[np.float64]:
        raise ImportError(
            "numba is required for fast_numba; install with 'pip install numba'"
        )
