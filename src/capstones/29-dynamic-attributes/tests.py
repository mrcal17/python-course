from __future__ import annotations

from starter import Wrapped


# ---------- Construction ----------

def test_construction_with_dict():
    w = Wrapped({"a": 1})
    assert w.a == 1


def test_construction_with_list():
    w = Wrapped([{"a": 1}, {"a": 2}])
    assert w[0].a == 1
    assert w[1].a == 2


def test_construction_empty_dict():
    w = Wrapped({})
    # Should construct without error; accessing anything raises AttributeError.
    try:
        _ = w.anything
    except AttributeError:
        return
    assert False, "expected AttributeError"


# ---------- Attribute access: leaves ----------

def test_string_leaf():
    w = Wrapped({"name": "Ada"})
    assert w.name == "Ada"


def test_int_leaf():
    w = Wrapped({"count": 42})
    assert w.count == 42


def test_bool_leaf():
    w = Wrapped({"active": True})
    assert w.active is True


def test_none_leaf():
    w = Wrapped({"nothing": None})
    assert w.nothing is None


# ---------- Attribute access: nested dicts ----------

def test_one_level_nested_dict():
    w = Wrapped({"a": {"b": 1}})
    inner = w.a
    assert isinstance(inner, Wrapped)
    assert inner.b == 1


def test_two_level_nested_dict():
    w = Wrapped({"a": {"b": {"c": 1}}})
    assert w.a.b.c == 1


def test_nested_dict_chain_through_attributes():
    data = {"user": {"address": {"city": "Paris", "zip": "75001"}}}
    w = Wrapped(data)
    assert w.user.address.city == "Paris"
    assert w.user.address.zip == "75001"


# ---------- Attribute access: lists of dicts ----------

def test_list_of_dicts_indexing():
    w = Wrapped([{"x": 10}, {"x": 20}, {"x": 30}])
    assert w[0].x == 10
    assert w[1].x == 20
    assert w[2].x == 30


def test_list_of_dicts_length():
    w = Wrapped([{"x": 1}, {"x": 2}, {"x": 3}])
    assert len(w) == 3


def test_list_of_dicts_iteration():
    w = Wrapped([{"x": 1}, {"x": 2}])
    xs = [item.x for item in w]
    assert xs == [1, 2]


def test_list_nested_under_attribute():
    data = {"tags": [{"name": "python"}, {"name": "json"}]}
    w = Wrapped(data)
    # w.tags might be a Wrapped around the list, or a plain list of Wrapped.
    # Either way, indexing should produce something with a `.name` attr.
    assert w.tags[0].name == "python"
    assert w.tags[1].name == "json"


def test_list_of_scalars_preserved():
    # A list of non-dict values: the elements should not need wrapping.
    w = Wrapped({"nums": [1, 2, 3]})
    # Access it via attribute then index.
    nums = w.nums
    assert nums[0] == 1
    assert nums[2] == 3


# ---------- Missing attributes and hasattr ----------

def test_missing_attribute_raises_attribute_error():
    w = Wrapped({"a": 1})
    try:
        _ = w.missing
    except AttributeError:
        return
    except KeyError:
        assert False, "leaked KeyError instead of AttributeError"
    assert False, "no exception raised for missing attribute"


def test_hasattr_returns_false_for_missing():
    w = Wrapped({"a": 1})
    assert hasattr(w, "missing") is False


def test_hasattr_returns_true_for_present():
    w = Wrapped({"a": 1})
    assert hasattr(w, "a") is True


def test_getattr_with_default():
    w = Wrapped({"a": 1})
    assert getattr(w, "missing", "fallback") == "fallback"
    assert getattr(w, "a", "fallback") == 1


# ---------- __dir__ ----------

def test_dir_includes_top_level_keys():
    w = Wrapped({"alpha": 1, "beta": 2, "gamma": 3})
    d = dir(w)
    assert "alpha" in d
    assert "beta" in d
    assert "gamma" in d


def test_dir_reflects_current_dict():
    w = Wrapped({"only_key": 1})
    d = dir(w)
    assert "only_key" in d


# ---------- Subscript fallback for reserved words ----------

def test_subscript_access_reserved_word_class():
    # "class" is a Python keyword; dotted syntax is a SyntaxError.
    w = Wrapped({"class": "Hero", "name": "Link"})
    assert w["class"] == "Hero"
    assert w.name == "Link"


def test_subscript_access_reserved_word_for():
    w = Wrapped({"for": "loop", "other": 5})
    assert w["for"] == "loop"


def test_subscript_access_reserved_word_nested():
    w = Wrapped({"outer": {"def": 1}})
    assert w.outer["def"] == 1


def test_subscript_access_normal_key_also_works():
    # Subscript should work for any key, not just reserved words.
    w = Wrapped({"name": "Ada"})
    assert w["name"] == "Ada"


# ---------- __repr__ ----------

def test_repr_starts_with_wrapped():
    w = Wrapped({"a": 1})
    assert repr(w).startswith("Wrapped(")


def test_repr_ends_with_closing_paren():
    w = Wrapped({"a": 1})
    assert repr(w).endswith(")")


def test_repr_contains_keys():
    w = Wrapped({"alpha": 1, "beta": 2})
    r = repr(w)
    assert "alpha" in r
    assert "beta" in r


def test_repr_of_list_backed():
    w = Wrapped([{"x": 1}, {"x": 2}])
    r = repr(w)
    assert r.startswith("Wrapped(")
    assert "x" in r


# ---------- Integration ----------

def test_deep_mixed_structure():
    data = {
        "team": {
            "name": "Research",
            "members": [
                {"name": "Ada", "role": "lead"},
                {"name": "Grace", "role": "engineer"},
            ],
        },
        "active": True,
    }
    w = Wrapped(data)
    assert w.team.name == "Research"
    assert w.team.members[0].name == "Ada"
    assert w.team.members[1].role == "engineer"
    assert w.active is True
