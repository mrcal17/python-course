from __future__ import annotations

import time

from starter import Document, EventEmitter, Loggable, Timestamped


# ---------- EventEmitter in isolation ----------

def test_event_emitter_constructs():
    e = EventEmitter()
    assert e is not None


def test_event_emitter_emit_with_no_subscribers_is_noop():
    e = EventEmitter()
    # Must not raise.
    e.emit("nobody-listening", 1, 2, 3)


def test_event_emitter_single_subscriber_receives_event():
    e = EventEmitter()
    received = []
    e.subscribe("ping", lambda *args: received.append(args))
    e.emit("ping", "hello")
    assert received == [("hello",)]


def test_event_emitter_multiple_subscribers_all_fire():
    e = EventEmitter()
    calls = []
    e.subscribe("x", lambda: calls.append("a"))
    e.subscribe("x", lambda: calls.append("b"))
    e.subscribe("x", lambda: calls.append("c"))
    e.emit("x")
    assert calls == ["a", "b", "c"]


def test_event_emitter_subscribers_are_isolated_per_event():
    e = EventEmitter()
    a_calls, b_calls = [], []
    e.subscribe("a", lambda: a_calls.append(1))
    e.subscribe("b", lambda: b_calls.append(1))
    e.emit("a")
    assert a_calls == [1]
    assert b_calls == []


def test_event_emitter_forwards_args_to_handler():
    e = EventEmitter()
    received = []
    e.subscribe("evt", lambda x, y: received.append((x, y)))
    e.emit("evt", 10, 20)
    assert received == [(10, 20)]


def test_event_emitter_registries_are_per_instance():
    a = EventEmitter()
    b = EventEmitter()
    a_calls = []
    a.subscribe("x", lambda: a_calls.append(1))
    b.emit("x")  # should not fire a's handler
    assert a_calls == []


# ---------- Timestamped in isolation ----------

def test_timestamped_constructs_with_created_at():
    t = Timestamped()
    assert hasattr(t, "created_at")


def test_timestamped_constructs_with_updated_at():
    t = Timestamped()
    assert hasattr(t, "updated_at")


def test_timestamped_created_and_updated_initially_equal():
    t = Timestamped()
    assert t.created_at == t.updated_at


def test_timestamped_touch_updates_updated_at():
    t = Timestamped()
    original_updated = t.updated_at
    time.sleep(0.01)
    t.touch()
    assert t.updated_at > original_updated


def test_timestamped_touch_does_not_change_created_at():
    t = Timestamped()
    original_created = t.created_at
    time.sleep(0.01)
    t.touch()
    assert t.created_at == original_created


# ---------- Loggable in isolation (wrapping a bare emit) ----------

def test_loggable_initializes_empty_log_buffer():
    class Bare:
        def emit(self, event_name, *args):
            pass

    class L(Loggable, Bare):
        pass

    ell = L()
    assert ell.log_buffer == []


def test_loggable_records_event_emissions():
    class Bare:
        def emit(self, event_name, *args):
            pass

    class L(Loggable, Bare):
        pass

    ell = L()
    ell.emit("a", 1)
    ell.emit("b", "x", "y")
    assert ell.log_buffer == [("a", (1,)), ("b", ("x", "y"))]


def test_loggable_forwards_emit_to_next_in_mro():
    calls = []

    class Bare:
        def emit(self, event_name, *args):
            calls.append((event_name, args))

    class L(Loggable, Bare):
        pass

    ell = L()
    ell.emit("evt", 42)
    assert calls == [("evt", (42,))]


# ---------- Document composition ----------

def test_document_mro_is_declared_order():
    assert Document.__mro__ == (
        Document,
        Loggable,
        Timestamped,
        EventEmitter,
        object,
    )


def test_document_constructs_with_title():
    d = Document("draft")
    assert d.title == "draft"


def test_document_has_created_at_from_timestamped():
    d = Document("draft")
    assert hasattr(d, "created_at")


def test_document_has_updated_at_from_timestamped():
    d = Document("draft")
    assert hasattr(d, "updated_at")


def test_document_has_log_buffer_from_loggable():
    d = Document("draft")
    assert d.log_buffer == []


def test_document_has_subscribe_from_event_emitter():
    d = Document("draft")
    # Should not raise
    d.subscribe("any", lambda *a: None)


def test_document_set_title_updates_title():
    d = Document("draft")
    d.set_title("final")
    assert d.title == "final"


def test_document_set_title_calls_touch():
    d = Document("draft")
    original_updated = d.updated_at
    time.sleep(0.01)
    d.set_title("final")
    assert d.updated_at > original_updated


def test_document_set_title_emits_title_changed_event():
    d = Document("draft")
    received = []
    d.subscribe("title-changed", lambda new: received.append(new))
    d.set_title("final")
    assert received == ["final"]


def test_document_set_title_is_logged():
    d = Document("draft")
    d.set_title("final")
    assert d.log_buffer == [("title-changed", ("final",))]


def test_document_emit_runs_through_loggable_before_emitter():
    # Loggable is earlier in the MRO than EventEmitter, so the log entry
    # must be appended BEFORE the subscriber is called.
    d = Document("draft")
    order = []

    def handler(new_title):
        # By the time the subscriber runs, the log should already contain the event.
        order.append(("subscriber", list(d.log_buffer)))

    d.subscribe("title-changed", handler)
    d.set_title("final")
    assert order == [("subscriber", [("title-changed", ("final",))])]


def test_document_multiple_set_titles_all_logged():
    d = Document("v0")
    d.set_title("v1")
    d.set_title("v2")
    d.set_title("v3")
    assert d.log_buffer == [
        ("title-changed", ("v1",)),
        ("title-changed", ("v2",)),
        ("title-changed", ("v3",)),
    ]


def test_document_direct_emit_is_also_logged():
    d = Document("draft")
    d.emit("custom-event", 1, 2)
    assert d.log_buffer == [("custom-event", (1, 2))]


def test_document_instances_have_independent_log_buffers():
    a = Document("a")
    b = Document("b")
    a.emit("x")
    assert a.log_buffer == [("x", ())]
    assert b.log_buffer == []


def test_document_instances_have_independent_subscribers():
    a = Document("a")
    b = Document("b")
    received = []
    a.subscribe("evt", lambda: received.append(1))
    b.emit("evt")
    assert received == []
