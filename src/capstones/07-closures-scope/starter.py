from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping


class InvalidTransition(Exception):
    """Raised by ``send`` when no transition is defined for (current_state, event)."""


def make_state_machine(
    states: Iterable[Hashable],
    initial: Hashable,
    transitions: Mapping[tuple[Hashable, Hashable], Hashable],
):
    """Build a state machine as a tuple of four closures.

    Returns ``(get_state, send, history, reset)``. See README.md for the full spec.

    Constraints:
      * No classes. Use only a factory function and nested closures.
      * Shared state lives in this function's frame and is accessed via
        ``nonlocal`` (for rebinding) and direct mutation (for containers).
      * Validate inputs once, here. Raise ``ValueError`` for:
          - ``initial not in states``
          - any state or next_state in ``transitions`` that is not in ``states``
    """
    raise NotImplementedError
