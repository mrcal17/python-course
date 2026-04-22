from __future__ import annotations

from collections.abc import Callable, Iterable, Hashable
from typing import Protocol, runtime_checkable


# ---------- Stack[T] ----------

class Stack[T]:
    def __init__(self) -> None:
        raise NotImplementedError

    def push(self, item: T) -> None:
        raise NotImplementedError

    def pop(self) -> T:
        raise NotImplementedError

    def peek(self) -> T:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError


# ---------- LRUCache[K, V] ----------

class LRUCache[K: Hashable, V]:
    def __init__(self, max_size: int) -> None:
        raise NotImplementedError

    def get(self, key: K) -> V | None:
        raise NotImplementedError

    def put(self, key: K, value: V) -> None:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError

    def __contains__(self, key: K) -> bool:
        raise NotImplementedError


# ---------- Pipeline[In, Out] ----------

class Pipeline[In, Out]:
    def __init__(self) -> None:
        raise NotImplementedError

    def then[Next](self, fn: Callable[[Out], Next]) -> "Pipeline[In, Next]":
        raise NotImplementedError

    def run(self, value: In) -> Out:
        raise NotImplementedError


# ---------- SupportsLen protocol and longest ----------

@runtime_checkable
class SupportsLen(Protocol):
    def __len__(self) -> int: ...


def longest[T: SupportsLen](xs: Iterable[T]) -> T:
    raise NotImplementedError
