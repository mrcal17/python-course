from __future__ import annotations

import pytest

from starter import Config, Singleton


# ---------- Test isolation ----------
# Every test resets the singletons it touches so ordering does not matter.

@pytest.fixture(autouse=True)
def _reset_all_singletons():
    Config.reset_instance()
    yield
    Config.reset_instance()


# ---------- Singleton identity (single subclass) ----------

def test_two_config_calls_return_same_instance():
    a = Config()
    b = Config()
    assert a is b


def test_three_config_calls_return_same_instance():
    a = Config()
    b = Config()
    c = Config()
    assert a is b is c


def test_config_is_instance_of_config():
    c = Config()
    assert isinstance(c, Config)


def test_config_is_instance_of_singleton():
    c = Config()
    assert isinstance(c, Singleton)


# ---------- __init__ runs only once per subclass ----------

def test_second_call_does_not_reset_attributes():
    a = Config(debug=True, timeout=99)
    b = Config(debug=False, timeout=1)  # args ignored — already initialized
    assert b.debug is True
    assert b.timeout == 99


def test_state_persists_across_construction_calls():
    a = Config()
    a.set("feature_x", True)
    b = Config()
    assert b.get("feature_x") is True


def test_overrides_not_wiped_by_second_init():
    a = Config()
    a.set("k", 1)
    _ = Config()
    _ = Config()
    assert a.get("k") == 1


# ---------- set / get API ----------

def test_get_returns_none_for_missing_key():
    c = Config()
    assert c.get("nonexistent") is None


def test_set_and_get_roundtrip():
    c = Config()
    c.set("alpha", 42)
    assert c.get("alpha") == 42


def test_set_overwrites_previous_value():
    c = Config()
    c.set("k", 1)
    c.set("k", 2)
    assert c.get("k") == 2


# ---------- Defaults ----------

def test_default_debug_is_false():
    c = Config()
    assert c.debug is False


def test_default_timeout_is_30():
    c = Config()
    assert c.timeout == 30


def test_first_call_respects_arguments():
    c = Config(debug=True, timeout=5)
    assert c.debug is True
    assert c.timeout == 5


# ---------- reset_instance ----------

def test_reset_instance_creates_new_object():
    a = Config()
    Config.reset_instance()
    b = Config()
    assert a is not b


def test_reset_instance_allows_new_init_args():
    a = Config(debug=True, timeout=99)
    Config.reset_instance()
    b = Config(debug=False, timeout=1)
    assert b.debug is False
    assert b.timeout == 1


def test_reset_instance_clears_overrides():
    c = Config()
    c.set("k", 1)
    Config.reset_instance()
    fresh = Config()
    assert fresh.get("k") is None


def test_reset_instance_is_classmethod():
    # Callable on the class without an instance.
    Config.reset_instance()
    c = Config()
    assert c is Config()


def test_reset_instance_safe_when_never_constructed():
    Config.reset_instance()  # no current instance
    Config.reset_instance()  # idempotent
    c = Config()
    assert isinstance(c, Config)


# ---------- Per-subclass isolation ----------

def test_two_subclasses_have_separate_instances():
    class A(Singleton):
        __slots__ = ()
        def __init__(self):
            pass

    class B(Singleton):
        __slots__ = ()
        def __init__(self):
            pass

    try:
        a = A()
        b = B()
        assert a is not b
        assert isinstance(a, A)
        assert isinstance(b, B)
    finally:
        A.reset_instance()
        B.reset_instance()


def test_subclass_reset_does_not_affect_other_subclass():
    class A(Singleton):
        __slots__ = ()
        def __init__(self):
            pass

    class B(Singleton):
        __slots__ = ()
        def __init__(self):
            pass

    try:
        a1 = A()
        b1 = B()
        A.reset_instance()
        a2 = A()
        b2 = B()
        assert a1 is not a2  # A was reset
        assert b1 is b2      # B was NOT reset
    finally:
        A.reset_instance()
        B.reset_instance()


def test_config_reset_does_not_leak_to_sibling_subclass():
    class Other(Singleton):
        __slots__ = ()
        def __init__(self):
            pass

    try:
        c1 = Config()
        o1 = Other()
        Config.reset_instance()
        o2 = Other()
        assert o1 is o2
    finally:
        Other.reset_instance()


# ---------- __slots__ enforcement ----------

def test_singleton_base_has_no_dict():
    class Minimal(Singleton):
        __slots__ = ()
        def __init__(self):
            pass

    try:
        m = Minimal()
        with pytest.raises(AttributeError):
            m.__dict__
    finally:
        Minimal.reset_instance()


def test_config_has_no_dict():
    c = Config()
    with pytest.raises(AttributeError):
        c.__dict__


def test_cannot_set_arbitrary_attribute_on_config():
    c = Config()
    with pytest.raises(AttributeError):
        c.arbitrary_field = 123  # not in __slots__


def test_slotted_subclass_rejects_unknown_attrs():
    class Minimal(Singleton):
        __slots__ = ()
        def __init__(self):
            pass

    try:
        m = Minimal()
        with pytest.raises(AttributeError):
            m.whatever = 1
    finally:
        Minimal.reset_instance()


# ---------- The `super().__init__()` gotcha ----------
#
# A subclass that just calls super().__init__() and then runs custom logic
# will STILL double-run the custom logic on every `cls()` call — because
# super().__init__() does not magically prevent the caller's subsequent
# lines from executing. The subclass must guard itself with the same
# `if already-initialized: return` pattern.
#
# The `Config` subclass in this capstone already does this correctly, which
# is why `test_overrides_not_wiped_by_second_init` passes. These tests
# confirm the same pattern extends to arbitrary subclasses.

def test_guarded_subclass_init_runs_exactly_once():
    # A correctly guarded subclass: its init body runs exactly once.
    class Counter(Singleton):
        __slots__ = ("count",)

        def __init__(self):
            if getattr(self, "_initialized", False):
                return
            super().__init__()
            self.count = getattr(self, "count", 0) + 1

    try:
        c1 = Counter()
        assert c1.count == 1
        c2 = Counter()
        assert c2 is c1
        assert c2.count == 1  # still 1 — guard stopped re-entry
        _ = Counter()
        _ = Counter()
        assert c2.count == 1  # still 1 after many calls
    finally:
        Counter.reset_instance()


def test_reset_allows_guarded_init_to_run_again():
    class Counter(Singleton):
        __slots__ = ("count",)

        def __init__(self):
            if getattr(self, "_initialized", False):
                return
            super().__init__()
            self.count = 1

    try:
        c1 = Counter()
        assert c1.count == 1
        Counter.reset_instance()
        c2 = Counter()
        assert c1 is not c2
        assert c2.count == 1
    finally:
        Counter.reset_instance()


def test_config_overrides_survive_many_reconstruction_calls():
    # The analogue of the `Counter` test above, but against the shipped
    # `Config` subclass — proves that its guard is in place.
    c = Config(debug=True, timeout=99)
    c.set("flag", "on")
    for _ in range(5):
        _ = Config()
    again = Config()
    assert again.debug is True
    assert again.timeout == 99
    assert again.get("flag") == "on"
