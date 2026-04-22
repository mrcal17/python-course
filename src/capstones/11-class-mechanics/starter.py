from __future__ import annotations
from typing import Any


class Singleton:
    """
    Base class: every subclass of `Singleton` is itself a singleton.

    - Exactly one instance per subclass.
    - `__init__` runs only the first time a given subclass is constructed.
    - `reset_instance()` clears the cached instance for one subclass only.
    - `__slots__` prevents attribute bloat on the base.
    """

    __slots__ = ("_initialized",)

    _instances: dict[type, "Singleton"] = {}

    def __new__(cls, *args: Any, **kwargs: Any) -> "Singleton":
        raise NotImplementedError

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError

    @classmethod
    def reset_instance(cls) -> None:
        raise NotImplementedError


class Config(Singleton):
    """
    Worked example subclass. Holds a debug flag, a timeout, and an
    overrides dict. As a `Singleton` subclass, every `Config()` returns
    the same instance, and state persists across calls.
    """

    __slots__ = ("debug", "timeout", "_overrides")

    def __init__(self, debug: bool = False, timeout: int = 30) -> None:
        raise NotImplementedError

    def set(self, key: str, value: Any) -> None:
        raise NotImplementedError

    def get(self, key: str) -> Any:
        raise NotImplementedError
