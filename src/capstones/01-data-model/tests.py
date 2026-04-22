from __future__ import annotations

from starter import Vector2D


# ---------- Construction ----------

def test_construction_sets_x_attribute():
    v = Vector2D(3, 4)
    assert v.x == 3


def test_construction_sets_y_attribute():
    v = Vector2D(3, 4)
    assert v.y == 4


def test_construction_accepts_floats():
    v = Vector2D(1.5, -2.25)
    assert (v.x, v.y) == (1.5, -2.25)


# ---------- __repr__ ----------

def test_repr_starts_with_class_name():
    assert repr(Vector2D(3, 4)).startswith("Vector2D(")


def test_repr_is_eval_roundtrippable():
    v = Vector2D(3.0, 4.0)
    assert eval(repr(v)) == v


def test_repr_roundtrips_negative_and_float():
    v = Vector2D(-1.5, 2.25)
    assert eval(repr(v)) == v


# ---------- __str__ ----------

def test_str_differs_from_repr():
    v = Vector2D(3, 4)
    assert str(v) != repr(v)


def test_str_contains_both_components():
    s = str(Vector2D(3, 4))
    assert "3" in s and "4" in s


# ---------- __eq__ ----------

def test_eq_equal_vectors():
    assert Vector2D(1, 2) == Vector2D(1, 2)


def test_eq_unequal_vectors():
    assert Vector2D(1, 2) != Vector2D(1, 3)


def test_eq_with_non_vector_does_not_raise():
    # Should NOT raise; either returns False or NotImplemented (which Python
    # then turns into False when comparing with !=/==).
    result = (Vector2D(1, 2) == "not a vector")
    assert result is False


# ---------- __hash__ ----------

def test_hash_consistent_with_eq():
    assert hash(Vector2D(1, 2)) == hash(Vector2D(1, 2))


def test_hash_usable_as_dict_key():
    d = {Vector2D(1, 2): "a", Vector2D(3, 4): "b"}
    assert d[Vector2D(1, 2)] == "a"


def test_hash_usable_in_set_deduplicates():
    s = {Vector2D(1, 2), Vector2D(1, 2), Vector2D(3, 4)}
    assert len(s) == 2


# ---------- __abs__ ----------

def test_abs_345_triangle():
    assert abs(Vector2D(3, 4)) == 5.0


def test_abs_zero_vector():
    assert abs(Vector2D(0, 0)) == 0.0


def test_abs_handles_negatives():
    assert abs(Vector2D(-3, -4)) == 5.0


# ---------- __bool__ ----------

def test_bool_zero_vector_is_false():
    assert bool(Vector2D(0, 0)) is False


def test_bool_x_only_is_true():
    assert bool(Vector2D(1, 0)) is True


def test_bool_y_only_is_true():
    assert bool(Vector2D(0, 1)) is True


def test_bool_both_nonzero_is_true():
    assert bool(Vector2D(1, 1)) is True


# ---------- __add__ ----------

def test_add_two_vectors():
    assert Vector2D(1, 2) + Vector2D(3, 4) == Vector2D(4, 6)


# ---------- __sub__ ----------

def test_sub_two_vectors():
    assert Vector2D(5, 7) - Vector2D(2, 3) == Vector2D(3, 4)


# ---------- __mul__ ----------

def test_mul_positive_scalar():
    assert Vector2D(2, 3) * 4 == Vector2D(8, 12)


def test_mul_negative_scalar():
    assert Vector2D(2, 3) * -1 == Vector2D(-2, -3)


def test_mul_zero_scalar():
    assert Vector2D(2, 3) * 0 == Vector2D(0, 0)


# ---------- __neg__ ----------

def test_neg_flips_signs():
    assert -Vector2D(3, -4) == Vector2D(-3, 4)


# ---------- __iter__ ----------

def test_iter_enables_unpacking():
    x, y = Vector2D(3, 4)
    assert (x, y) == (3, 4)


def test_iter_enables_list_conversion():
    assert list(Vector2D(3, 4)) == [3, 4]


def test_iter_enables_tuple_conversion():
    assert tuple(Vector2D(3, 4)) == (3, 4)


# ---------- Interaction / integration ----------

def test_sum_of_vectors_with_start():
    total = sum([Vector2D(1, 0), Vector2D(0, 1)], start=Vector2D(0, 0))
    assert total == Vector2D(1, 1)


def test_set_of_vectors_membership():
    s = {Vector2D(1, 2), Vector2D(3, 4)}
    assert Vector2D(1, 2) in s


def test_dict_keyed_by_vectors_roundtrip():
    d = {Vector2D(0, 0): "origin", Vector2D(1, 1): "diag"}
    assert d[Vector2D(1, 1)] == "diag"
