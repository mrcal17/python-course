from __future__ import annotations
from typing import Any


class Handler:
    """Base class for the plugin handler dispatch system.

    Subclasses auto-register themselves via `__init_subclass__` using a
    string `handles` kwarg on the class header:

        class EmailHandler(Handler, handles="email"):
            def handle(self, payload): ...

    A subclass that omits `handles=` is an abstract intermediate and is
    NOT registered.
    """

    registry: dict[str, type] = {}

    def __init_subclass__(cls, *, handles: str | None = None, **kwargs: Any) -> None:
        raise NotImplementedError

    @classmethod
    def dispatch(cls, kind: str, payload: Any) -> Any:
        raise NotImplementedError

    @classmethod
    def unregister(cls, kind: str) -> None:
        raise NotImplementedError


def validate_handler(cls: type) -> type:
    """Class decorator: assert that `cls` defines a callable `handle` method.

    Raises TypeError at decoration time if the check fails.
    """
    raise NotImplementedError
