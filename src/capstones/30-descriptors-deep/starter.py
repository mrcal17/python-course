from __future__ import annotations

from datetime import date
from typing import Any, ClassVar


_MISSING = object()


class Field:
    """Base descriptor for orm_lite fields.

    Stores per-instance values in instance.__dict__ under a mangled name
    (_ClassName__field). Subclasses override _validate for per-type checks
    and optionally override _serialize / _deserialize for save/load.
    """

    def __init__(self, default: Any = _MISSING, required: bool = True) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    def __get__(self, instance: object, owner: type) -> Any:
        raise NotImplementedError

    def __set__(self, instance: object, value: Any) -> None:
        raise NotImplementedError

    def _validate(self, value: Any) -> None:
        """Raise on invalid input. Default: no-op."""
        raise NotImplementedError

    def _serialize(self, value: Any) -> Any:
        """Convert stored value into dict-safe form. Default: identity."""
        raise NotImplementedError

    def _deserialize(self, value: Any) -> Any:
        """Convert dict-form back to stored form. Default: identity."""
        raise NotImplementedError


class IntField(Field):
    """Validates that value is an int (not bool). Enforces optional min/max bounds."""

    def __init__(
        self,
        min: int | None = None,
        max: int | None = None,
        default: Any = _MISSING,
        required: bool = True,
    ) -> None:
        raise NotImplementedError

    def _validate(self, value: Any) -> None:
        raise NotImplementedError


class StrField(Field):
    """Validates that value is a str. Enforces optional max_length and pattern (re.fullmatch)."""

    def __init__(
        self,
        max_length: int | None = None,
        pattern: str | None = None,
        default: Any = _MISSING,
        required: bool = True,
    ) -> None:
        raise NotImplementedError

    def _validate(self, value: Any) -> None:
        raise NotImplementedError


class BoolField(Field):
    """Validates that value is exactly a bool."""

    def __init__(self, default: Any = _MISSING, required: bool = True) -> None:
        raise NotImplementedError

    def _validate(self, value: Any) -> None:
        raise NotImplementedError


class DateField(Field):
    """Validates that value is a datetime.date (but NOT a datetime.datetime).

    Serializes as ISO-format string; deserializes via date.fromisoformat.
    """

    def __init__(self, default: Any = _MISSING, required: bool = True) -> None:
        raise NotImplementedError

    def _validate(self, value: Any) -> None:
        raise NotImplementedError

    def _serialize(self, value: Any) -> Any:
        raise NotImplementedError

    def _deserialize(self, value: Any) -> Any:
        raise NotImplementedError


class Model:
    """Base class: subclasses declare Field descriptors; __init_subclass__ collects them.

    __init__ takes keyword arguments and assigns each through the descriptors
    so validation runs on construction.
    save_to_dict / load_from_dict round-trip through the field descriptors.
    """

    _fields: ClassVar[dict[str, Field]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        raise NotImplementedError

    def __init__(self, **kwargs: Any) -> None:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError

    def save_to_dict(self) -> dict[str, Any]:
        raise NotImplementedError

    @classmethod
    def load_from_dict(cls, data: dict[str, Any]) -> "Model":
        raise NotImplementedError
