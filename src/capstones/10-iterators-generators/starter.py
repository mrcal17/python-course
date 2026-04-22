from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable, Iterator


def read_jsonl(path: str | Path) -> Iterator[dict]:
    """Open a JSON-Lines file and yield one parsed dict per line.

    Must be a generator — the file should stay open only while values are
    being pulled, and close cleanly on exhaustion or garbage collection.
    Blank lines should be skipped.
    """
    raise NotImplementedError


def filter_records(
    records: Iterable[dict],
    predicate: Callable[[dict], bool],
) -> Iterator[dict]:
    """Yield only records where ``predicate(record)`` is truthy. Lazy."""
    raise NotImplementedError


def select_fields(
    records: Iterable[dict],
    fields: Iterable[str],
) -> Iterator[dict]:
    """Yield dicts containing only the named fields.

    Missing fields are omitted (no KeyError). Lazy.
    """
    raise NotImplementedError


def batch(records: Iterable[dict], size: int) -> Iterator[list[dict]]:
    """Yield lists of up to ``size`` records. The final batch may be smaller.

    Raises ValueError if ``size < 1``. Lazy — must not materialize the input.
    """
    raise NotImplementedError


def tee_and_count(
    records: Iterable[dict],
) -> tuple[Iterator[dict], Callable[[], int]]:
    """Return (passthrough, count_fn).

    ``passthrough`` yields the same values as ``records`` in order.
    ``count_fn()`` returns the number of values pulled through so far.
    Must NOT eagerly consume ``records``.
    """
    raise NotImplementedError


def summarize(records: Iterable[dict], by: str, agg: str) -> dict:
    """Group by ``by`` and aggregate each group.

    ``agg`` is one of:
      - ``"count"``
      - ``"sum:<field>"``, ``"avg:<field>"``, ``"min:<field>"``, ``"max:<field>"``

    Records with the ``by`` field missing go into a ``None`` bucket.
    Records missing the aggregated field are skipped for non-count aggs.
    Consumes ``records`` to completion.
    """
    raise NotImplementedError


def top_n(
    records: Iterable[dict],
    key_fn: Callable[[dict], object],
    n: int,
) -> list[dict]:
    """Return the n records with the largest key_fn(record), descending.

    Ties broken by insertion order (stable). Should use heapq.nlargest.
    """
    raise NotImplementedError
