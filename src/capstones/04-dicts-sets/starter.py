from __future__ import annotations
from typing import Any, Iterator


class MultiIndex:
    def __init__(self) -> None:
        self._records: dict[Any, dict] = {}
        self._indexes: dict[str, dict[Any, set]] = {}

    def insert(self, record: dict) -> None:
        raise NotImplementedError

    def get(self, id: Any) -> dict:
        raise NotImplementedError

    def index(self, field: str) -> None:
        raise NotImplementedError

    def where(self, field: str, value: Any) -> list[dict]:
        raise NotImplementedError

    def distinct(self, field: str) -> set:
        raise NotImplementedError

    def delete(self, id: Any) -> None:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError

    def __contains__(self, id: Any) -> bool:
        raise NotImplementedError

    def __iter__(self) -> Iterator[dict]:
        raise NotImplementedError
