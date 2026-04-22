"""
Pure-Python 2D diffusion step (provided — do not modify).

This is the reference implementation: slow, obvious, stdlib-only. The tests
use its output as the correctness target for the NumPy and numba versions.

The algorithm: at each timestep, every interior cell of `grid` is replaced
with the average of its four neighbors (Jacobi iteration for the 2D heat
equation). Boundary cells are held fixed. The update is synchronous — the
new grid depends only on the old grid.
"""

from __future__ import annotations


def diffuse(grid: list[list[float]], n_steps: int) -> list[list[float]]:
    """Run `n_steps` Jacobi iterations on a 2D grid.

    Parameters
    ----------
    grid : list[list[float]]
        Rectangular 2D grid. Rows must all have the same length.
    n_steps : int
        Number of timesteps to run. Must be >= 0.

    Returns
    -------
    list[list[float]]
        A new grid with the stencil applied `n_steps` times. The input is
        not modified.
    """
    if n_steps < 0:
        raise ValueError("n_steps must be non-negative")
    if not grid or not grid[0]:
        # Empty or degenerate grid: return a deep copy unchanged.
        return [row[:] for row in grid]

    rows = len(grid)
    cols = len(grid[0])

    # Start from a deep copy so we do not mutate the input.
    current = [row[:] for row in grid]

    if n_steps == 0 or rows < 3 or cols < 3:
        # No interior cells to update.
        return current

    for _ in range(n_steps):
        nxt = [row[:] for row in current]  # boundary preserved by this copy
        for i in range(1, rows - 1):
            for j in range(1, cols - 1):
                nxt[i][j] = (
                    current[i - 1][j]
                    + current[i + 1][j]
                    + current[i][j - 1]
                    + current[i][j + 1]
                ) / 4.0
        current = nxt
    return current
