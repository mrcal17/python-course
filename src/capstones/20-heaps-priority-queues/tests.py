from __future__ import annotations

from starter import EventScheduler


# ---------- Construction ----------

def test_new_scheduler_is_empty():
    s = EventScheduler()
    assert len(s) == 0


def test_new_scheduler_next_event_is_none():
    s = EventScheduler()
    assert s.next_event() is None


def test_new_scheduler_peek_is_none():
    s = EventScheduler()
    assert s.peek() is None


# ---------- schedule + next_event round-trip ----------

def test_schedule_single_event_roundtrip():
    s = EventScheduler()
    s.schedule(1.0, "tick", None)
    assert s.next_event() == (1.0, "tick", None)


def test_schedule_payload_roundtrip():
    s = EventScheduler()
    s.schedule(2.5, "deliver", {"to": "alice", "msg": "hi"})
    when, name, payload = s.next_event()
    assert (when, name) == (2.5, "deliver")
    assert payload == {"to": "alice", "msg": "hi"}


def test_schedule_increments_len():
    s = EventScheduler()
    s.schedule(1.0, "a")
    assert len(s) == 1
    s.schedule(2.0, "b")
    assert len(s) == 2
    s.schedule(3.0, "c")
    assert len(s) == 3


def test_next_event_decrements_len():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    s.next_event()
    assert len(s) == 1
    s.next_event()
    assert len(s) == 0


# ---------- Ordering by `when` ----------

def test_events_pop_in_time_order_ascending():
    s = EventScheduler()
    s.schedule(3.0, "third")
    s.schedule(1.0, "first")
    s.schedule(2.0, "second")
    names = [s.next_event()[1] for _ in range(3)]
    assert names == ["first", "second", "third"]


def test_events_handle_float_times():
    s = EventScheduler()
    s.schedule(1.1, "b")
    s.schedule(1.05, "a")
    s.schedule(1.2, "c")
    names = [s.next_event()[1] for _ in range(3)]
    assert names == ["a", "b", "c"]


def test_next_event_after_drained_is_none():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.next_event()
    assert s.next_event() is None


# ---------- Tie-breaking by insertion order ----------

def test_ties_break_fifo_by_insertion():
    s = EventScheduler()
    s.schedule(5.0, "first")
    s.schedule(5.0, "second")
    s.schedule(5.0, "third")
    names = [s.next_event()[1] for _ in range(3)]
    assert names == ["first", "second", "third"]


def test_ties_with_uncomparable_payloads_do_not_crash():
    # Two events at the same time, with payloads that have no natural __lt__.
    # If the scheduler falls through to comparing payloads, this will crash.
    class Opaque:
        pass
    s = EventScheduler()
    s.schedule(1.0, "a", Opaque())
    s.schedule(1.0, "b", Opaque())   # would raise in a naive implementation
    s.schedule(1.0, "c", Opaque())
    names = [s.next_event()[1] for _ in range(3)]
    assert names == ["a", "b", "c"]


# ---------- peek ----------

def test_peek_does_not_remove():
    s = EventScheduler()
    s.schedule(1.0, "a")
    assert s.peek() == (1.0, "a", None)
    assert len(s) == 1
    assert s.peek() == (1.0, "a", None)
    assert len(s) == 1


def test_peek_shows_earliest():
    s = EventScheduler()
    s.schedule(3.0, "later")
    s.schedule(1.0, "sooner")
    s.schedule(2.0, "mid")
    assert s.peek()[1] == "sooner"


def test_peek_then_next_event_agree():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    peeked = s.peek()
    popped = s.next_event()
    assert peeked == popped


# ---------- cancel before popping ----------

def test_cancel_by_name_removes_from_len():
    s = EventScheduler()
    s.schedule(1.0, "keep")
    s.schedule(2.0, "drop")
    cancelled = s.cancel(lambda name, payload: name == "drop")
    assert cancelled == 1
    assert len(s) == 1


def test_cancel_by_payload():
    s = EventScheduler()
    s.schedule(1.0, "msg", {"user": "alice"})
    s.schedule(2.0, "msg", {"user": "bob"})
    s.schedule(3.0, "msg", {"user": "alice"})
    n = s.cancel(lambda name, payload: payload.get("user") == "alice")
    assert n == 2
    assert len(s) == 1
    when, name, payload = s.next_event()
    assert payload["user"] == "bob"


def test_cancel_skips_cancelled_on_next_event():
    s = EventScheduler()
    s.schedule(1.0, "doomed")
    s.schedule(2.0, "survivor")
    s.cancel(lambda name, payload: name == "doomed")
    result = s.next_event()
    assert result == (2.0, "survivor", None)


def test_cancel_all_returns_none_from_next_event():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    s.cancel(lambda name, payload: True)
    assert s.next_event() is None
    assert len(s) == 0


def test_cancel_twice_only_counts_once():
    s = EventScheduler()
    s.schedule(1.0, "x")
    first = s.cancel(lambda name, payload: name == "x")
    second = s.cancel(lambda name, payload: name == "x")
    assert first == 1
    assert second == 0
    assert len(s) == 0


def test_cancel_peek_skips_cancelled_top():
    s = EventScheduler()
    s.schedule(1.0, "drop")
    s.schedule(2.0, "keep")
    s.cancel(lambda name, payload: name == "drop")
    assert s.peek() == (2.0, "keep", None)


def test_cancel_predicate_never_matches_returns_zero():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    n = s.cancel(lambda name, payload: name == "nonexistent")
    assert n == 0
    assert len(s) == 2


# ---------- run_until ----------

def test_run_until_yields_due_events_in_order():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    s.schedule(3.0, "c")
    s.schedule(4.0, "d")
    fired = list(s.run_until(2.5))
    assert [e[1] for e in fired] == ["a", "b"]


def test_run_until_stops_when_next_is_too_late():
    s = EventScheduler()
    s.schedule(5.0, "future")
    fired = list(s.run_until(1.0))
    assert fired == []
    assert len(s) == 1   # didn't remove the future event


def test_run_until_inclusive_of_time():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    s.schedule(3.0, "c")
    fired = list(s.run_until(2.0))
    assert [e[1] for e in fired] == ["a", "b"]   # b at t=2.0 included


def test_run_until_drains_to_infinity():
    s = EventScheduler()
    for t in [1.0, 2.0, 3.0]:
        s.schedule(t, f"e{t}")
    fired = list(s.run_until(float("inf")))
    assert len(fired) == 3
    assert len(s) == 0


def test_run_until_skips_cancelled():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "drop")
    s.schedule(3.0, "c")
    s.cancel(lambda name, payload: name == "drop")
    fired = list(s.run_until(5.0))
    names = [e[1] for e in fired]
    assert names == ["a", "c"]


def test_run_until_cancel_during_iteration_still_skips():
    # Cancelling before the iterator reaches the event must skip it.
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    s.schedule(3.0, "c")
    seen = []
    it = s.run_until(5.0)
    seen.append(next(it))                      # "a"
    s.cancel(lambda name, payload: name == "b")
    for ev in it:
        seen.append(ev)
    names = [e[1] for e in seen]
    assert names == ["a", "c"]


def test_run_until_empty_scheduler_yields_nothing():
    s = EventScheduler()
    assert list(s.run_until(100.0)) == []


# ---------- Active count invariants ----------

def test_active_count_after_mixed_operations():
    s = EventScheduler()
    s.schedule(1.0, "a")
    s.schedule(2.0, "b")
    s.schedule(3.0, "c")
    s.schedule(4.0, "d")
    s.cancel(lambda name, payload: name in ("b", "d"))
    assert len(s) == 2
    s.next_event()    # pops "a"
    assert len(s) == 1
    s.next_event()    # pops "c" (b is cancelled and skipped internally)
    assert len(s) == 0
    assert s.next_event() is None


