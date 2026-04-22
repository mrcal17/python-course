from __future__ import annotations

from typing import Any, Iterator


# Module-level sentinel for "this key is deleted at this scope."
# Identity-compared, never equal to any legitimate value.
MISSING: Any = object()


class ScopedConfig:
    """A configuration overlay with context-manager-scoped overrides.

    Construct with a baseline dict. Use ``config.override(**kwargs)`` as a
    context manager to push a scope; on exit the previous configuration is
    restored. Overrides nest; exiting unwinds in reverse order. Pass
    ``MISSING`` as a value to delete a key for the duration of the scope.
    """

    def __init__(self, base: dict) -> None:
        raise NotImplementedError

    # ---------- dict-like read API ----------

    def __getitem__(self, key: str) -> Any:
        raise NotImplementedError

    def get(self, key: str, default: Any = None) -> Any:
        raise NotImplementedError

    def __contains__(self, key: object) -> bool:
        raise NotImplementedError

    def __iter__(self) -> Iterator[str]:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError

    # ---------- snapshot ----------

    def snapshot(self) -> dict:
        """Return a plain, independent dict of the currently effective config."""
        raise NotImplementedError

    # ---------- context manager + decorator forms ----------

    def override(self, **kwargs: Any):
        """Return a context manager that applies the given overrides in the block.

        Pass ``MISSING`` as a value to delete a key within the scope. On exit
        (clean or exceptional), the previous configuration is restored.
        """
        raise NotImplementedError

    def overriding(self, **kwargs: Any):
        """Decorator form: each call to the decorated function runs inside
        ``with self.override(**kwargs)``.
        """
        raise NotImplementedError
