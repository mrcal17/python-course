from __future__ import annotations
from typing import Iterator, Self


class Polynomial:
    def __init__(self, *coeffs: float) -> None:
        # Store coefficients low-to-high in degree. Trim trailing zeros so that
        # Polynomial(1, 2, 0, 0) is the same polynomial as Polynomial(1, 2).
        # The zero polynomial is represented by an empty tuple of coefficients.
        raise NotImplementedError

    def __repr__(self) -> str:
        # Eval-roundtrippable: Polynomial(1, 2, 3). Zero poly is Polynomial().
        raise NotImplementedError

    def __str__(self) -> str:
        # Math-pretty: "3x^2 + 2x + 1", "0" for the zero polynomial.
        # Skip zero coefficients. Omit the "1" on non-constant terms.
        # Omit x^0 and x^1 exponents.
        raise NotImplementedError

    def __eq__(self, other: object) -> bool:
        # Equal to another Polynomial when coefficients match (after trim).
        # Also equal to an int/float when self is constant and equal to it.
        # Return NotImplemented for other types.
        raise NotImplementedError

    def __hash__(self) -> int:
        # Must be consistent with __eq__. Constant poly must hash like the scalar.
        raise NotImplementedError

    def __add__(self, other: object) -> "Polynomial":
        raise NotImplementedError

    def __radd__(self, other: object) -> "Polynomial":
        raise NotImplementedError

    def __sub__(self, other: object) -> "Polynomial":
        raise NotImplementedError

    def __rsub__(self, other: object) -> "Polynomial":
        raise NotImplementedError

    def __mul__(self, other: object) -> "Polynomial":
        raise NotImplementedError

    def __rmul__(self, other: object) -> "Polynomial":
        raise NotImplementedError

    def __neg__(self) -> "Polynomial":
        raise NotImplementedError

    def __call__(self, x: float) -> float:
        # Evaluate at x using Horner's method.
        raise NotImplementedError

    def __len__(self) -> int:
        # Degree + 1 (number of stored coefficients after trim).
        raise NotImplementedError

    def __getitem__(self, i: int) -> float:
        # Coefficient of x^i. Returns 0 for i >= len(self).
        # Raises IndexError for negative i.
        raise NotImplementedError

    def __iter__(self) -> Iterator[float]:
        # Yield coefficients low-to-high.
        raise NotImplementedError

    def degree(self) -> int:
        # Degree of the polynomial. Zero polynomial has degree -1.
        raise NotImplementedError

    def derivative(self) -> "Polynomial":
        # Return a new Polynomial representing d/dx of self.
        raise NotImplementedError
