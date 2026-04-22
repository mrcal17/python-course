from __future__ import annotations

from typing import Any, Callable, Iterator


class EventScheduler:
    """A min-heap-backed event queue with lazy cancellation.

    Events carry a firing time, a name, and an optional payload. They pop in
    order of (when, insertion_order), so ties on `when` break FIFO.

    Cancelled events remain in the underlying heap but are skipped when popped;
    this avoids an O(n) heap scan on `cancel`. The cost is some transient wasted
    space, which is reclaimed on the next `peek` / `next_event` / `run_until`
    that happens to see each cancelled entry at the top.
    """

    def __init__(self) -> None:
        # You'll need:
        # - the heap itself (a list),
        # - an insertion counter for FIFO tie-breaking and unique event ids,
        # - a cancellation set (or dict) keyed by event id,
        # - an O(1) active count.
        raise NotImplementedError

    def __len__(self) -> int:
        """Return the number of active (non-cancelled) events. Must be O(1)."""
        raise NotImplementedError

    def schedule(self, when: float, event_name: str, payload: Any = None) -> None:
        """Enqueue an event. Ties on `when` must pop in insertion order."""
        raise NotImplementedError

    def next_event(self) -> tuple[float, str, Any] | None:
        """Pop and return the earliest active event, skipping cancelled ones.

        Returns None if there are no active events.
        """
        raise NotImplementedError

    def peek(self) -> tuple[float, str, Any] | None:
        """Return the earliest active event without popping it.

        May discard cancelled entries from the top of the heap as it searches.
        Returns None if there are no active events.
        """
        raise NotImplementedError

    def run_until(self, time: float) -> Iterator[tuple[float, str, Any]]:
        """Yield active events with `when <= time`, in order.

        Cancelled events are skipped. The iterator stops (without raising) once
        the next active event would fire after `time`, or the scheduler is empty.
        """
        raise NotImplementedError

    def cancel(self, predicate: Callable[[str, Any], bool]) -> int:
        """Mark every active event matching `predicate(event_name, payload)`
        as cancelled. Returns the number of events newly cancelled.

        Must not mutate the heap (lazy cancellation). Cancelling an event that
        is already cancelled or has already fired is a no-op.
        """
        raise NotImplementedError
