from __future__ import annotations

import time
from typing import Any, Callable


class EventEmitter:
    """Subscribe/emit mixin. Each instance owns its own handler registry."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError

    def subscribe(self, event_name: str, handler: Callable[..., Any]) -> None:
        raise NotImplementedError

    def emit(self, event_name: str, *args: Any) -> None:
        raise NotImplementedError


class Timestamped:
    """Timestamp mixin. Sets created_at / updated_at; `touch()` bumps updated_at."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError

    def touch(self) -> None:
        raise NotImplementedError


class Loggable:
    """Logging mixin. Wraps `emit` to record every event into `log_buffer`,
    then forwards to the next `emit` in the MRO.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError

    def emit(self, event_name: str, *args: Any) -> None:
        raise NotImplementedError


class Document(Loggable, Timestamped, EventEmitter):
    """Composition of the three mixins. Represents a document with a title."""

    def __init__(self, title: str) -> None:
        raise NotImplementedError

    def set_title(self, title: str) -> None:
        raise NotImplementedError
