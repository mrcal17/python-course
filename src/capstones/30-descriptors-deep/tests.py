from __future__ import annotations

from datetime import date, datetime

import pytest

from starter import BoolField, DateField, Field, IntField, Model, StrField


# ---------- Field base: descriptor mechanics ----------


def test_field_class_level_access_returns_descriptor():
    class Thing(Model):
        x = IntField()
    assert isinstance(Thing.x, Field)


def test_field_storage_uses_mangled_name():
    class Thing(Model):
        x = IntField()
    t = Thing(x=5)
    assert "_Thing__x" in t.__dict__
    assert t.__dict__["_Thing__x"] == 5
    # public name should NOT appear in the instance dict
    assert "x" not in t.__dict__


def test_field_per_instance_isolation():
    class Thing(Model):
        x = IntField()
    a = Thing(x=1)
    b = Thing(x=2)
    assert a.x == 1
    assert b.x == 2


def test_field_read_before_set_raises_attribute_error():
    # direct Field usage outside of a Model-constructed instance
    class Thing:
        x = IntField(required=False)
    t = Thing()
    with pytest.raises(AttributeError):
        _ = t.x


def test_field_read_before_set_returns_default_when_set():
    class Thing:
        x = IntField(default=0, required=False)
    t = Thing()
    assert t.x == 0


# ---------- IntField ----------


def test_int_field_accepts_int():
    class Thing(Model):
        x = IntField()
    t = Thing(x=7)
    assert t.x == 7


def test_int_field_rejects_str():
    class Thing(Model):
        x = IntField()
    with pytest.raises(TypeError):
        Thing(x="seven")


def test_int_field_rejects_bool_even_though_bool_is_int_subclass():
    class Thing(Model):
        x = IntField()
    with pytest.raises(TypeError):
        Thing(x=True)
    with pytest.raises(TypeError):
        Thing(x=False)


def test_int_field_min_bound_enforced():
    class Thing(Model):
        x = IntField(min=0)
    with pytest.raises(ValueError):
        Thing(x=-1)
    t = Thing(x=0)
    assert t.x == 0


def test_int_field_max_bound_enforced():
    class Thing(Model):
        x = IntField(max=100)
    with pytest.raises(ValueError):
        Thing(x=101)
    t = Thing(x=100)
    assert t.x == 100


# ---------- StrField ----------


def test_str_field_accepts_str():
    class Thing(Model):
        s = StrField()
    t = Thing(s="hi")
    assert t.s == "hi"


def test_str_field_rejects_non_str():
    class Thing(Model):
        s = StrField()
    with pytest.raises(TypeError):
        Thing(s=123)


def test_str_field_max_length_enforced():
    class Thing(Model):
        s = StrField(max_length=3)
    t = Thing(s="hey")
    assert t.s == "hey"
    with pytest.raises(ValueError):
        Thing(s="hello")


def test_str_field_pattern_enforced():
    class Thing(Model):
        s = StrField(pattern=r"[A-Z]{3}")
    t = Thing(s="ABC")
    assert t.s == "ABC"
    with pytest.raises(ValueError):
        Thing(s="abc")


# ---------- BoolField ----------


def test_bool_field_accepts_true_and_false():
    class Thing(Model):
        flag = BoolField()
    a = Thing(flag=True)
    b = Thing(flag=False)
    assert a.flag is True
    assert b.flag is False


def test_bool_field_rejects_int_zero_and_one():
    class Thing(Model):
        flag = BoolField()
    with pytest.raises(TypeError):
        Thing(flag=1)
    with pytest.raises(TypeError):
        Thing(flag=0)


# ---------- DateField ----------


def test_date_field_accepts_date():
    class Thing(Model):
        d = DateField()
    t = Thing(d=date(2024, 1, 1))
    assert t.d == date(2024, 1, 1)


def test_date_field_rejects_datetime():
    class Thing(Model):
        d = DateField()
    with pytest.raises(TypeError):
        Thing(d=datetime(2024, 1, 1, 12, 0))


def test_date_field_rejects_str():
    class Thing(Model):
        d = DateField()
    with pytest.raises(TypeError):
        Thing(d="2024-01-01")


# ---------- Model construction ----------


def test_model_init_assigns_through_descriptors():
    class User(Model):
        name = StrField()
        age = IntField()
    u = User(name="Ada", age=36)
    assert u.name == "Ada"
    assert u.age == 36


def test_model_init_validates_in_init():
    class User(Model):
        age = IntField()
    with pytest.raises(TypeError):
        User(age="thirty")


def test_model_assignment_after_init_validates():
    class User(Model):
        age = IntField(min=0, max=150)
    u = User(age=30)
    u.age = 40
    assert u.age == 40
    with pytest.raises(ValueError):
        u.age = 200


def test_model_missing_required_field_raises():
    class User(Model):
        name = StrField()
        age = IntField()
    with pytest.raises(TypeError):
        User(name="Ada")   # missing age


def test_model_unknown_kwarg_raises():
    class User(Model):
        name = StrField()
    with pytest.raises(TypeError):
        User(name="Ada", nickname="A")


def test_model_default_used_when_not_provided():
    class User(Model):
        name = StrField(default="anonymous", required=False)
    u = User()
    assert u.name == "anonymous"


def test_model_collects_fields_from_subclass():
    class User(Model):
        name = StrField()
        age = IntField()
    assert set(User._fields.keys()) == {"name", "age"}


# ---------- save_to_dict / load_from_dict ----------


def test_save_to_dict_basic():
    class User(Model):
        name = StrField()
        age = IntField()
    u = User(name="Ada", age=36)
    assert u.save_to_dict() == {"name": "Ada", "age": 36}


def test_save_to_dict_with_date_serializes_isoformat():
    class User(Model):
        d = DateField()
    u = User(d=date(2024, 1, 15))
    assert u.save_to_dict() == {"d": "2024-01-15"}


def test_load_from_dict_roundtrip_simple():
    class User(Model):
        name = StrField()
        age = IntField()
    u = User(name="Ada", age=36)
    u2 = User.load_from_dict(u.save_to_dict())
    assert u2.name == "Ada"
    assert u2.age == 36


def test_load_from_dict_parses_date_string():
    class User(Model):
        d = DateField()
    u = User.load_from_dict({"d": "2024-01-15"})
    assert u.d == date(2024, 1, 15)


def test_full_roundtrip_with_all_field_types():
    class User(Model):
        name = StrField(max_length=64)
        age = IntField(min=0, max=150)
        active = BoolField()
        birthday = DateField()
    u = User(name="Ada", age=36, active=True, birthday=date(1815, 12, 10))
    serialized = u.save_to_dict()
    u2 = User.load_from_dict(serialized)
    assert u2.name == u.name
    assert u2.age == u.age
    assert u2.active == u.active
    assert u2.birthday == u.birthday


# ---------- __repr__ ----------


def test_repr_is_roundtrippable_for_simple_types():
    class User(Model):
        name = StrField()
        age = IntField()
    u = User(name="Ada", age=36)
    assert repr(u) == "User(name='Ada', age=36)"


# ---------- custom subclass ----------


def test_custom_field_subclass():
    # user extends Field via IntField subclass with extra validation
    class EvenIntField(IntField):
        def _validate(self, value):
            super()._validate(value)
            if value % 2 != 0:
                raise ValueError(f"{self.public_name}: must be even")

    class Thing(Model):
        n = EvenIntField()

    t = Thing(n=4)
    assert t.n == 4
    with pytest.raises(ValueError):
        Thing(n=5)
    # still catches non-int
    with pytest.raises(TypeError):
        Thing(n="4")


# ---------- __slots__ incompatibility (deliberate) ----------


def test_slots_on_standalone_class_breaks_field_storage():
    # The Field descriptors store values in instance.__dict__ under a mangled
    # name. A class with __slots__ (and no __dict__ slot) has no __dict__ for
    # the descriptor to write to, so assignment must fail. This is the
    # deliberate trade-off from section 2 of Module 30: the mangled-name-in-
    # __dict__ storage strategy is incompatible with __slots__, and that's
    # made observable here.
    class Thing:
        __slots__ = ()
        x = IntField()

    t = Thing()
    with pytest.raises(AttributeError):
        t.x = 5
