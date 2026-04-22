from __future__ import annotations
from typing import Self


class Vector2D:
    def __init__(self, x: float, y: float) -> None:
        self.x: float = x
        self.y: float = y

    def __repr__(self) -> str:
        raise NotImplementedError

    def __str__(self) -> str:
        raise NotImplementedError

    def __eq__(self, other: object) -> bool:
        raise NotImplementedError

    def __hash__(self) -> int:
        raise NotImplementedError

    def __abs__(self) -> float:
        raise NotImplementedError

    def __bool__(self) -> bool:
        raise NotImplementedError

    def __add__(self, other: Self) -> Self:
        raise NotImplementedError

    def __sub__(self, other: Self) -> Self:
        raise NotImplementedError

    def __mul__(self, scalar: float) -> Self:
        raise NotImplementedError

    def __neg__(self) -> Self:
        raise NotImplementedError

    def __iter__(self):
        raise NotImplementedError
