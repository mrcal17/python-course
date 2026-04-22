from __future__ import annotations

import pytest

from starter import Handler, validate_handler


# ---------- Test isolation ----------
#
# These tests define subclasses of `Handler`. Because registration is
# global (class-level), we clean up after each test using an autouse
# fixture that snapshots the registry and restores it afterwards.


@pytest.fixture(autouse=True)
def _restore_registry():
    snapshot = dict(Handler.registry)
    yield
    Handler.registry.clear()
    Handler.registry.update(snapshot)


# ---------- Auto-registration ----------

def test_subclass_with_handles_is_registered_automatically():
    class EmailHandler(Handler, handles="email-1"):
        def handle(self, payload):
            return ("email-1", payload)

    assert "email-1" in Handler.registry
    assert Handler.registry["email-1"] is EmailHandler


def test_handles_attribute_is_set_on_subclass():
    class SmsHandler(Handler, handles="sms-1"):
        def handle(self, payload):
            return payload

    assert SmsHandler.handles == "sms-1"


def test_two_different_handlers_both_registered():
    class A(Handler, handles="kind-a"):
        def handle(self, payload):
            return "a"

    class B(Handler, handles="kind-b"):
        def handle(self, payload):
            return "b"

    assert Handler.registry["kind-a"] is A
    assert Handler.registry["kind-b"] is B


def test_registry_is_iterable_for_debug_dump():
    class X(Handler, handles="dbg-x"):
        def handle(self, payload):
            return payload

    class Y(Handler, handles="dbg-y"):
        def handle(self, payload):
            return payload

    keys = sorted(Handler.registry.keys())
    assert "dbg-x" in keys
    assert "dbg-y" in keys


# ---------- Abstract intermediates ----------

def test_intermediate_class_without_handles_is_not_registered():
    class AbstractAsync(Handler):
        """No handles= kwarg — abstract intermediate."""
        pass

    # The abstract class exists as a Python class but is NOT in the registry.
    assert AbstractAsync not in Handler.registry.values()


def test_concrete_subclass_of_abstract_intermediate_is_registered():
    class AbstractAsync(Handler):
        pass

    class EmailAsync(AbstractAsync, handles="email-async"):
        def handle(self, payload):
            return payload

    assert Handler.registry["email-async"] is EmailAsync


def test_deep_inheritance_registers_only_classes_with_handles():
    class Level1(Handler):
        pass

    class Level2(Level1):
        pass

    class Level3(Level2, handles="level3-concrete"):
        def handle(self, payload):
            return payload

    # Only Level3 is registered.
    assert "level3-concrete" in Handler.registry
    assert Level1 not in Handler.registry.values()
    assert Level2 not in Handler.registry.values()
    assert Handler.registry["level3-concrete"] is Level3


# ---------- Duplicate detection ----------

def test_duplicate_handles_raises_at_class_creation_time():
    class First(Handler, handles="dup-1"):
        def handle(self, payload):
            return payload

    with pytest.raises(ValueError):
        class Second(Handler, handles="dup-1"):
            def handle(self, payload):
                return payload


def test_duplicate_error_message_mentions_the_key():
    class Original(Handler, handles="dup-2"):
        def handle(self, payload):
            return payload

    try:
        class Clash(Handler, handles="dup-2"):
            def handle(self, payload):
                return payload
    except ValueError as e:
        assert "dup-2" in str(e)
    else:
        assert False, "should have raised ValueError"


def test_duplicate_does_not_overwrite_original():
    class Keep(Handler, handles="dup-3"):
        def handle(self, payload):
            return "keep"

    try:
        class Overwrite(Handler, handles="dup-3"):
            def handle(self, payload):
                return "overwrite"
    except ValueError:
        pass

    # The original must still be registered.
    assert Handler.registry["dup-3"] is Keep


# ---------- Dispatch ----------

def test_dispatch_routes_to_the_right_handler():
    class Upper(Handler, handles="upper-1"):
        def handle(self, payload):
            return payload.upper()

    result = Handler.dispatch("upper-1", "hello")
    assert result == "HELLO"


def test_dispatch_calls_handle_with_payload():
    class Collector(Handler, handles="collect-1"):
        def handle(self, payload):
            return {"got": payload}

    assert Handler.dispatch("collect-1", 42) == {"got": 42}


def test_dispatch_returns_handler_result():
    class Identity(Handler, handles="id-1"):
        def handle(self, payload):
            return payload

    assert Handler.dispatch("id-1", [1, 2, 3]) == [1, 2, 3]


def test_dispatch_with_unknown_kind_raises_keyerror():
    with pytest.raises(KeyError):
        Handler.dispatch("this-kind-does-not-exist", None)


def test_dispatch_error_mentions_unknown_kind():
    try:
        Handler.dispatch("nope-xyz", None)
    except KeyError as e:
        assert "nope-xyz" in str(e)
    else:
        assert False, "should have raised KeyError"


def test_dispatch_does_not_cache_handler_instance_between_calls():
    # Each dispatch should instantiate fresh (or at least not leak state
    # between calls in a way that breaks independent invocations).
    class Counter(Handler, handles="counter-1"):
        def __init__(self):
            self.n = 0

        def handle(self, payload):
            self.n += 1
            return self.n

    r1 = Handler.dispatch("counter-1", None)
    r2 = Handler.dispatch("counter-1", None)
    assert r1 == 1 and r2 == 1  # fresh instance each time


# ---------- @validate_handler ----------

def test_validate_handler_accepts_class_with_handle_method():
    @validate_handler
    class Good:
        def handle(self, payload):
            return payload

    # Must return the class unchanged.
    assert Good.__name__ == "Good"
    assert callable(Good().handle)


def test_validate_handler_rejects_class_without_handle():
    with pytest.raises(TypeError):
        @validate_handler
        class Bad:
            def process(self, payload):  # wrong name
                return payload


def test_validate_handler_rejects_class_where_handle_is_not_callable():
    with pytest.raises(TypeError):
        @validate_handler
        class NotCallable:
            handle = "this is a string, not a method"


def test_validate_handler_error_mentions_the_class_name():
    try:
        @validate_handler
        class MissingHandle:
            pass
    except TypeError as e:
        assert "MissingHandle" in str(e)
    else:
        assert False, "should have raised TypeError"


def test_validate_handler_on_subclass_that_inherits_handle():
    class Base:
        def handle(self, payload):
            return payload

    @validate_handler
    class Sub(Base):
        pass

    # Inherited `handle` counts as "defines handle" for validation.
    assert Sub().handle(1) == 1


# ---------- unregister ----------

def test_unregister_removes_from_registry():
    class Temp(Handler, handles="temp-1"):
        def handle(self, payload):
            return payload

    assert "temp-1" in Handler.registry
    Handler.unregister("temp-1")
    assert "temp-1" not in Handler.registry


def test_unregister_allows_reregistration():
    class First(Handler, handles="slot-1"):
        def handle(self, payload):
            return "first"

    Handler.unregister("slot-1")

    class Second(Handler, handles="slot-1"):
        def handle(self, payload):
            return "second"

    # Because we unregistered first, this is not a duplicate.
    assert Handler.registry["slot-1"] is Second


def test_unregister_unknown_kind_raises_keyerror():
    with pytest.raises(KeyError):
        Handler.unregister("never-registered-xyz")


# ---------- Integration / invariants ----------

def test_super_is_called_so_object_init_subclass_sees_empty_kwargs():
    # If __init_subclass__ forgets to consume `handles` before calling
    # super(), object.__init_subclass__ will reject the unknown kwarg.
    # This test just confirms the base path works.
    class Smoke(Handler, handles="smoke-1"):
        def handle(self, payload):
            return payload

    assert Handler.registry["smoke-1"] is Smoke


def test_registry_is_shared_class_attribute_not_per_subclass():
    # The registry should live on Handler itself — subclasses access the
    # same dict, not a fresh one per subclass.
    class Probe(Handler, handles="probe-1"):
        def handle(self, payload):
            return payload

    assert Probe.registry is Handler.registry


def test_full_flow_register_dispatch_unregister():
    class FullFlow(Handler, handles="flow-1"):
        def handle(self, payload):
            return payload * 2

    # Register happened at class creation.
    assert "flow-1" in Handler.registry
    # Dispatch works.
    assert Handler.dispatch("flow-1", 7) == 14
    # Unregister removes it.
    Handler.unregister("flow-1")
    assert "flow-1" not in Handler.registry
    # After unregister, dispatch fails.
    with pytest.raises(KeyError):
        Handler.dispatch("flow-1", 7)
