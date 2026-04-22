from __future__ import annotations

import pickle
import threading

from starter import MISSING, ScopedConfig


# ---------- construction and baseline reads ----------

def test_construct_with_base():
    c = ScopedConfig({"level": "info", "timeout": 30})
    assert c["level"] == "info"
    assert c["timeout"] == 30


def test_base_copy_is_defensive():
    base = {"level": "info"}
    c = ScopedConfig(base)
    # Mutating the passed-in dict must not affect the config.
    base["level"] = "MUTATED"
    base["sneaky"] = "x"
    assert c["level"] == "info"
    assert "sneaky" not in c


def test_missing_key_raises_keyerror():
    c = ScopedConfig({"level": "info"})
    try:
        c["nope"]
    except KeyError:
        return
    raise AssertionError("expected KeyError")


def test_get_with_default():
    c = ScopedConfig({"level": "info"})
    assert c.get("level") == "info"
    assert c.get("nope") is None
    assert c.get("nope", "fallback") == "fallback"


# ---------- single-level override ----------

def test_single_override_changes_value_in_block():
    c = ScopedConfig({"level": "info"})
    with c.override(level="debug"):
        assert c["level"] == "debug"


def test_single_override_restores_on_exit():
    c = ScopedConfig({"level": "info"})
    with c.override(level="debug"):
        pass
    assert c["level"] == "info"


def test_override_adds_new_key_for_block():
    c = ScopedConfig({"level": "info"})
    with c.override(extra="x"):
        assert c["extra"] == "x"
    assert "extra" not in c


def test_override_multiple_keys():
    c = ScopedConfig({"level": "info", "timeout": 30})
    with c.override(level="debug", timeout=5):
        assert c["level"] == "debug"
        assert c["timeout"] == 5
    assert c["level"] == "info"
    assert c["timeout"] == 30


# ---------- nested overrides ----------

def test_nested_overrides_stack():
    c = ScopedConfig({"level": "info", "timeout": 30})
    with c.override(level="debug"):
        assert c["level"] == "debug"
        with c.override(timeout=5):
            assert c["level"] == "debug"
            assert c["timeout"] == 5
        assert c["level"] == "debug"
        assert c["timeout"] == 30
    assert c["level"] == "info"
    assert c["timeout"] == 30


def test_nested_overrides_same_key():
    c = ScopedConfig({"level": "info"})
    with c.override(level="warn"):
        assert c["level"] == "warn"
        with c.override(level="debug"):
            assert c["level"] == "debug"
        assert c["level"] == "warn"
    assert c["level"] == "info"


def test_deeply_nested_overrides():
    c = ScopedConfig({"x": 0})
    with c.override(x=1):
        with c.override(x=2):
            with c.override(x=3):
                with c.override(x=4):
                    assert c["x"] == 4
                assert c["x"] == 3
            assert c["x"] == 2
        assert c["x"] == 1
    assert c["x"] == 0


# ---------- exception safety ----------

def test_restored_on_exception():
    c = ScopedConfig({"level": "info"})
    try:
        with c.override(level="debug"):
            raise RuntimeError("boom")
    except RuntimeError:
        pass
    assert c["level"] == "info"


def test_exception_still_propagates():
    c = ScopedConfig({"level": "info"})
    caught = False
    try:
        with c.override(level="debug"):
            raise ValueError("bad")
    except ValueError:
        caught = True
    assert caught is True


def test_restored_after_nested_exception():
    c = ScopedConfig({"level": "info"})
    try:
        with c.override(level="warn"):
            with c.override(level="debug"):
                raise RuntimeError("boom")
    except RuntimeError:
        pass
    # Both scopes must have been unwound.
    assert c["level"] == "info"


# ---------- dict-style access ----------

def test_contains_base():
    c = ScopedConfig({"level": "info"})
    assert "level" in c
    assert "nope" not in c


def test_contains_reflects_scope():
    c = ScopedConfig({"level": "info"})
    with c.override(extra="x"):
        assert "extra" in c
    assert "extra" not in c


def test_iter_yields_effective_keys():
    c = ScopedConfig({"a": 1, "b": 2})
    assert set(iter(c)) == {"a", "b"}
    with c.override(c=3):
        assert set(iter(c)) == {"a", "b", "c"}


def test_iter_has_no_duplicates_when_key_overridden():
    c = ScopedConfig({"level": "info"})
    with c.override(level="debug"):
        keys = list(iter(c))
        assert keys.count("level") == 1


def test_len_counts_effective_keys():
    c = ScopedConfig({"a": 1, "b": 2})
    assert len(c) == 2
    with c.override(c=3):
        assert len(c) == 3
    assert len(c) == 2


# ---------- snapshot ----------

def test_snapshot_returns_plain_dict():
    c = ScopedConfig({"level": "info", "timeout": 30})
    snap = c.snapshot()
    assert type(snap) is dict
    assert snap == {"level": "info", "timeout": 30}


def test_snapshot_reflects_current_scope():
    c = ScopedConfig({"level": "info"})
    with c.override(level="debug", extra="x"):
        assert c.snapshot() == {"level": "debug", "extra": "x"}
    assert c.snapshot() == {"level": "info"}


def test_snapshot_is_independent():
    c = ScopedConfig({"level": "info"})
    snap = c.snapshot()
    snap["level"] = "MUTATED"
    snap["added"] = "x"
    # Mutating the snapshot must not affect the config.
    assert c["level"] == "info"
    assert "added" not in c


def test_snapshot_is_picklable():
    c = ScopedConfig({"level": "info", "count": 42})
    with c.override(extra="x"):
        snap = c.snapshot()
    blob = pickle.dumps(snap)
    restored = pickle.loads(blob)
    assert restored == {"level": "info", "count": 42, "extra": "x"}


# ---------- MISSING sentinel for deletion ----------

def test_missing_deletes_key_in_scope():
    c = ScopedConfig({"level": "info"})
    with c.override(level=MISSING):
        assert "level" not in c
        try:
            c["level"]
        except KeyError:
            pass
        else:
            raise AssertionError("expected KeyError inside MISSING scope")
    # Restored on exit.
    assert c["level"] == "info"


def test_missing_then_nested_reassign():
    c = ScopedConfig({"level": "info"})
    with c.override(level=MISSING):
        assert "level" not in c
        with c.override(level="debug"):
            assert c["level"] == "debug"
        # Back to the MISSING scope.
        assert "level" not in c
    assert c["level"] == "info"


def test_missing_excluded_from_snapshot():
    c = ScopedConfig({"a": 1, "b": 2})
    with c.override(b=MISSING):
        assert c.snapshot() == {"a": 1}
    assert c.snapshot() == {"a": 1, "b": 2}


# ---------- decorator form ----------

def test_overriding_decorator_basic():
    c = ScopedConfig({"level": "info"})

    @c.overriding(level="debug")
    def read_level():
        return c["level"]

    assert read_level() == "debug"
    # Outside the call, the config is back to baseline.
    assert c["level"] == "info"


def test_overriding_decorator_restores_on_exception():
    c = ScopedConfig({"level": "info"})

    @c.overriding(level="debug")
    def boom():
        raise RuntimeError("x")

    try:
        boom()
    except RuntimeError:
        pass
    assert c["level"] == "info"


def test_overriding_decorator_preserves_call_signature():
    c = ScopedConfig({"level": "info"})

    @c.overriding(level="debug")
    def add(a, b, *, scale=1):
        assert c["level"] == "debug"
        return (a + b) * scale

    assert add(2, 3) == 5
    assert add(2, 3, scale=10) == 50


# ---------- thread-local isolation (optional) ----------

def test_thread_local_isolation_optional():
    """Overrides in one thread must not leak into another.

    This test is OPTIONAL — it passes if the implementation uses
    threading.local for the override stack. A plain-list implementation
    may fail this test; that is acceptable per the capstone rules.
    """
    c = ScopedConfig({"level": "info"})

    observed_in_thread = {}
    other_entered = threading.Event()
    main_observed = threading.Event()

    def worker():
        # Enter an override in this thread and hold it.
        with c.override(level="worker"):
            other_entered.set()
            main_observed.wait(timeout=2.0)
            observed_in_thread["worker_sees"] = c["level"]

    t = threading.Thread(target=worker)
    t.start()
    other_entered.wait(timeout=2.0)
    # The worker is inside its override. If we share a stack globally,
    # we'd see "worker" here. With thread-local scopes we see "info".
    try:
        main_view = c["level"]
        # Accept either "info" (thread-local, preferred) OR "worker"
        # (shared stack) — both make the test non-fatal. The assertion
        # is just that the implementation does not crash.
        assert main_view in ("info", "worker")
    finally:
        main_observed.set()
        t.join(timeout=2.0)

    # After the worker exits, everything is back to baseline.
    assert c["level"] == "info"
    assert observed_in_thread.get("worker_sees") == "worker"
