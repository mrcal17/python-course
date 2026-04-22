from __future__ import annotations

from typing import Any, Iterator


class Wrapped:
    """A JSON-to-object wrapper.

    Takes a JSON-like nested structure (dict, list, or any combination of
    those with scalar leaves) and exposes it as an object graph: nested
    dicts become attribute-accessible, lists become indexable/iterable,
    leaves come through untouched.
    """

    def __init__(self, data: Any) -> None:
        # Store the raw data under `_data`. Bypass our own __setattr__ if we
        # define one later; using object.__setattr__ here is the safe bootstrap.
        object.__setattr__(self, "_data", data)

    def __getattr__(self, name: str) -> Any:
        # Called only when normal lookup fails.
        # Look `name` up in self._data (if it's a dict); raise AttributeError
        # on miss (not KeyError!); wrap nested dicts/lists in Wrapped.
        raise NotImplementedError

    def __getitem__(self, key: Any) -> Any:
        # For list-backed instances, index into the list and wrap the result.
        # For dict-backed instances, look `key` up as a string key — this is
        # the subscript fallback for reserved words / name collisions.
        raise NotImplementedError

    def __iter__(self) -> Iterator[Any]:
        # For list-backed instances, yield each element (wrapped if it's a
        # dict or list, otherwise as-is).
        raise NotImplementedError

    def __len__(self) -> int:
        # Length of the underlying list (or dict).
        raise NotImplementedError

    def __dir__(self) -> list[str]:
        # For dict-backed instances, advertise the top-level keys for
        # tab-completion in IPython/Jupyter.
        raise NotImplementedError

    def __repr__(self) -> str:
        # "Wrapped(...)" around the underlying data's repr.
        raise NotImplementedError
