from __future__ import annotations
from typing import Any, Callable, Iterable, Iterator


def filter_rows(
    rows: Iterable[dict[str, Any]],
    predicate: Callable[[dict[str, Any]], bool],
) -> Iterator[dict[str, Any]]:
    raise NotImplementedError


def project(
    rows: Iterable[dict[str, Any]],
    fields: Iterable[str],
) -> Iterator[dict[str, Any]]:
    raise NotImplementedError


def group_by(
    rows: Iterable[dict[str, Any]],
    key_fn: Callable[[dict[str, Any]], Any],
) -> dict[Any, list[dict[str, Any]]]:
    raise NotImplementedError


def top_n(
    rows: Iterable[dict[str, Any]],
    key_fn: Callable[[dict[str, Any]], Any],
    n: int,
) -> list[dict[str, Any]]:
    raise NotImplementedError


def summarize(
    rows: Iterable[dict[str, Any]],
    by: str,
    agg: Callable[[list[dict[str, Any]]], Any],
) -> dict[Any, Any]:
    raise NotImplementedError
