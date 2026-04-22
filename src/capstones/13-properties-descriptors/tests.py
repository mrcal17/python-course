from __future__ import annotations

import pytest

from starter import OneOf, Pattern, Positional, Range, ReadOnly, Typed


# ---------- Typed ----------

def test_typed_accepts_correct_type():
    class Thing:
        x = Typed(int)
    t = Thing()
    t.x = 5
    assert t.x == 5


def test_typed_rejects_wrong_type():
    class Thing:
        x = Typed(int)
    t = Thing()
    with pytest.raises(TypeError):
        t.x = "five"


def test_typed_allow_none():
    class Thing:
        x = Typed(int, allow_none=True)
    t = Thing()
    t.x = None
    assert t.x is None
    t.x = 5
    assert t.x == 5


def test_typed_allow_none_false_by_default():
    class Thing:
        x = Typed(int)
    t = Thing()
    with pytest.raises(TypeError):
        t.x = None


def test_typed_per_instance_isolation():
    class Thing:
        x = Typed(int)
    a = Thing()
    b = Thing()
    a.x = 1
    b.x = 2
    assert a.x == 1
    assert b.x == 2


def test_typed_stores_in_instance_dict():
    class Thing:
        x = Typed(int)
    t = Thing()
    t.x = 42
    assert t.__dict__["x"] == 42


def test_typed_read_before_set_raises_attribute_error():
    class Thing:
        x = Typed(int)
    t = Thing()
    with pytest.raises(AttributeError):
        _ = t.x


def test_typed_class_level_access_returns_descriptor():
    class Thing:
        x = Typed(int)
    assert isinstance(Thing.x, Typed)


# ---------- Range ----------

def test_range_min_accepts_boundary():
    class Thing:
        x = Range(min=0)
    t = Thing()
    t.x = 0
    assert t.x == 0


def test_range_min_rejects_below():
    class Thing:
        x = Range(min=0)
    t = Thing()
    with pytest.raises(ValueError):
        t.x = -1


def test_range_max_accepts_boundary():
    class Thing:
        x = Range(max=100)
    t = Thing()
    t.x = 100
    assert t.x == 100


def test_range_max_rejects_above():
    class Thing:
        x = Range(max=100)
    t = Thing()
    with pytest.raises(ValueError):
        t.x = 101


def test_range_min_and_max_together():
    class Thing:
        x = Range(min=0, max=10)
    t = Thing()
    t.x = 5
    assert t.x == 5
    with pytest.raises(ValueError):
        t.x = -1
    with pytest.raises(ValueError):
        t.x = 11


def test_range_per_instance_isolation():
    class Thing:
        x = Range(min=0, max=10)
    a = Thing()
    b = Thing()
    a.x = 3
    b.x = 7
    assert a.x == 3 and b.x == 7


# ---------- Pattern ----------

def test_pattern_matches():
    class Thing:
        code = Pattern(r"[A-Z]{3}-\d{4}")
    t = Thing()
    t.code = "ABC-1234"
    assert t.code == "ABC-1234"


def test_pattern_rejects_non_match():
    class Thing:
        code = Pattern(r"[A-Z]{3}-\d{4}")
    t = Thing()
    with pytest.raises(ValueError):
        t.code = "abc-1234"


def test_pattern_fullmatch_required():
    # re.fullmatch means the ENTIRE string must match, not just a prefix.
    class Thing:
        code = Pattern(r"[A-Z]{3}")
    t = Thing()
    with pytest.raises(ValueError):
        t.code = "ABCD"    # extra char at the end; prefix matches but fullmatch doesn't


def test_pattern_rejects_non_string():
    class Thing:
        code = Pattern(r".*")
    t = Thing()
    with pytest.raises(TypeError):
        t.code = 123


# ---------- OneOf ----------

def test_oneof_accepts_choice():
    class Thing:
        role = OneOf("admin", "user", "guest")
    t = Thing()
    t.role = "admin"
    assert t.role == "admin"


def test_oneof_rejects_non_choice():
    class Thing:
        role = OneOf("admin", "user", "guest")
    t = Thing()
    with pytest.raises(ValueError):
        t.role = "hacker"


def test_oneof_non_string_choices():
    class Thing:
        level = OneOf(1, 2, 3)
    t = Thing()
    t.level = 2
    assert t.level == 2
    with pytest.raises(ValueError):
        t.level = 4


# ---------- Positional (composition) ----------

def test_positional_all_pass():
    class Thing:
        x = Positional(Typed(int), Range(min=0, max=100))
    t = Thing()
    t.x = 50
    assert t.x == 50


def test_positional_first_fails():
    class Thing:
        x = Positional(Typed(int), Range(min=0, max=100))
    t = Thing()
    with pytest.raises(TypeError):
        t.x = "fifty"


def test_positional_second_fails():
    class Thing:
        x = Positional(Typed(int), Range(min=0, max=100))
    t = Thing()
    with pytest.raises(ValueError):
        t.x = 200


def test_positional_stores_once_under_own_name():
    # Sub-descriptors should NOT get their own __dict__ slots.
    class Thing:
        x = Positional(Typed(int), Range(min=0, max=100))
    t = Thing()
    t.x = 42
    assert t.__dict__ == {"x": 42}


def test_positional_per_instance_isolation():
    class Thing:
        x = Positional(Typed(int), Range(min=0, max=100))
    a = Thing()
    b = Thing()
    a.x = 10
    b.x = 20
    assert a.x == 10 and b.x == 20


def test_positional_three_descriptors():
    class Thing:
        code = Positional(Typed(str), Pattern(r"[A-Z]{3}"), OneOf("ABC", "DEF"))
    t = Thing()
    t.code = "ABC"
    assert t.code == "ABC"
    with pytest.raises(ValueError):
        t.code = "XYZ"   # matches Typed + Pattern but not OneOf
    with pytest.raises(ValueError):
        t.code = "ab"    # matches Typed but not Pattern


# ---------- ReadOnly ----------

def test_readonly_first_set_works():
    class Thing:
        id = ReadOnly()
    t = Thing()
    t.id = 42
    assert t.id == 42


def test_readonly_second_set_raises():
    class Thing:
        id = ReadOnly()
    t = Thing()
    t.id = 42
    with pytest.raises(AttributeError):
        t.id = 43


def test_readonly_with_initial_returns_initial_before_set():
    class Thing:
        id = ReadOnly(initial=0)
    t = Thing()
    assert t.id == 0


def test_readonly_without_initial_raises_before_set():
    class Thing:
        id = ReadOnly()
    t = Thing()
    with pytest.raises(AttributeError):
        _ = t.id


def test_readonly_per_instance_independent():
    class Thing:
        id = ReadOnly()
    a = Thing()
    b = Thing()
    a.id = 1
    b.id = 2
    assert a.id == 1 and b.id == 2
    with pytest.raises(AttributeError):
        a.id = 99   # a was already set
    # b also can't be set twice
    with pytest.raises(AttributeError):
        b.id = 99


# ---------- Integration ----------

def test_realistic_class_composition():
    class User:
        name = Positional(Typed(str), Pattern(r"[A-Za-z ]+"))
        age = Positional(Typed(int), Range(min=0, max=150))
        role = OneOf("admin", "user", "guest")
        uid = ReadOnly()

        def __init__(self, name, age, role, uid):
            self.name = name
            self.age = age
            self.role = role
            self.uid = uid

    u = User("Ada Lovelace", 36, "admin", 1)
    assert u.name == "Ada Lovelace"
    assert u.age == 36
    assert u.role == "admin"
    assert u.uid == 1


def test_realistic_class_validation_fails_in_init():
    class User:
        age = Positional(Typed(int), Range(min=0, max=150))

        def __init__(self, age):
            self.age = age

    with pytest.raises(ValueError):
        User(200)
    with pytest.raises(TypeError):
        User("thirty")
