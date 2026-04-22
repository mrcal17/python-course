from __future__ import annotations

import re
from typing import Any


class Typed:
    """Descriptor that enforces an expected type on assignment.

    Typed(int) rejects non-ints with TypeError.
    Typed(str, allow_none=True) also accepts None.
    """

    def __init__(self, expected_type: type, allow_none: bool = False) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    def __get__(self, instance: object, owner: type) -> Any:
        raise NotImplementedError

    def __set__(self, instance: object, value: Any) -> None:
        raise NotImplementedError


class Range:
    """Descriptor that enforces min/max bounds on assignment.

    Range(min=0) raises ValueError on negatives.
    Range(max=100) raises ValueError above 100.
    Range(min=0, max=100) enforces both.
    Does NOT type-check; combine with Typed if needed.
    """

    def __init__(self, min: Any = None, max: Any = None) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    def __get__(self, instance: object, owner: type) -> Any:
        raise NotImplementedError

    def __set__(self, instance: object, value: Any) -> None:
        raise NotImplementedError


class Pattern:
    """Descriptor that enforces a regex match (via re.fullmatch) on assignment.

    Raises TypeError for non-strings, ValueError for strings that don't match.
    """

    def __init__(self, regex: str) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    def __get__(self, instance: object, owner: type) -> Any:
        raise NotImplementedError

    def __set__(self, instance: object, value: Any) -> None:
        raise NotImplementedError


class OneOf:
    """Descriptor that restricts a value to one of a set of choices.

    Raises ValueError if value not in the choices.
    """

    def __init__(self, *choices: Any) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    def __get__(self, instance: object, owner: type) -> Any:
        raise NotImplementedError

    def __set__(self, instance: object, value: Any) -> None:
        raise NotImplementedError


class Positional:
    """Composite descriptor: runs each sub-descriptor's validation in order.

    Positional(Typed(int), Range(min=0, max=100)) validates that a value is
    both an int AND in [0, 100]. Stores the value once, under its own name,
    in the instance __dict__.
    """

    def __init__(self, *descriptors: Any) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    def __get__(self, instance: object, owner: type) -> Any:
        raise NotImplementedError

    def __set__(self, instance: object, value: Any) -> None:
        raise NotImplementedError


class ReadOnly:
    """Descriptor that allows exactly one assignment per instance.

    Typically used for fields set once in __init__. A second assignment raises
    AttributeError. If `initial` is passed to the constructor, reading before
    first set returns `initial`; otherwise, reading before first set raises
    AttributeError.

    Sentinel: pass nothing for `initial` to get the "no default" behavior.
    """

    _MISSING = object()

    def __init__(self, initial: Any = _MISSING) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    def __get__(self, instance: object, owner: type) -> Any:
        raise NotImplementedError

    def __set__(self, instance: object, value: Any) -> None:
        raise NotImplementedError
