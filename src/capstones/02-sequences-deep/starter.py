from __future__ import annotations

from typing import Iterable, Iterator, Self


class RingBuffer:
    def __init__(self, capacity: int) -> None:
        raise NotImplementedError

    @classmethod
    def from_items(cls, capacity: int, items: Iterable) -> Self:
        raise NotImplementedError

    def push_back(self, item) -> None:
        raise NotImplementedError

    def push_front(self, item) -> None:
        raise NotImplementedError

    def pop_back(self):
        raise NotImplementedError

    def pop_front(self):
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError

    def __getitem__(self, i: int):
        raise NotImplementedError

    def __iter__(self) -> Iterator:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError
