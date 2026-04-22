"""
NumPy-vectorized 2D diffusion step.

Your task: implement `diffuse` so it produces the same result as
`slow_py.diffuse` (within floating-point tolerance) but runs at least
10x faster on a grid of ~100x100 with several timesteps.

Take a `numpy.ndarray` of dtype `float64` as input and return a new array
of the same shape and dtype. Do not mutate the input.

Hint: interior-cell averaging can be written in one line per timestep
using slice arithmetic on views. See README hint 1 if stuck.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


def diffuse(grid: NDArray[np.float64], n_steps: int) -> NDArray[np.float64]:
    raise NotImplementedError
