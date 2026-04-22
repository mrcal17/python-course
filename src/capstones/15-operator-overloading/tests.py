from __future__ import annotations

from starter import Polynomial


# ---------- Construction and trimming ----------

def test_construction_no_args_is_zero_poly():
    p = Polynomial()
    assert len(p) == 0
    assert p.degree() == -1


def test_construction_trims_trailing_zeros():
    p = Polynomial(1, 2, 0, 0)
    assert len(p) == 2
    assert p.degree() == 1


def test_all_zero_coeffs_is_zero_poly():
    assert Polynomial(0, 0, 0) == Polynomial()


# ---------- __repr__ and __str__ ----------

def test_repr_nonzero_roundtrips():
    p = Polynomial(1, 2, 3)
    assert eval(repr(p)) == p


def test_repr_zero_poly_is_empty_call():
    assert repr(Polynomial()) == "Polynomial()"


def test_str_zero_poly():
    assert str(Polynomial()) == "0"


def test_str_simple_ascending_coeffs():
    # 1 + 2x + 3x^2 displayed high-to-low
    assert str(Polynomial(1, 2, 3)) == "3x^2 + 2x + 1"


def test_str_omits_unit_coefficient_on_nonconstant_terms():
    # x^2 + x + 1 should not show "1x^2" or "1x"
    assert str(Polynomial(1, 1, 1)) == "x^2 + x + 1"


def test_str_handles_negative_coefficients():
    assert str(Polynomial(1, -2)) == "-2x + 1"


# ---------- __eq__ and __hash__ ----------

def test_eq_ignores_trailing_zeros():
    assert Polynomial(1, 2) == Polynomial(1, 2, 0, 0)


def test_eq_constant_poly_equals_scalar():
    assert Polynomial(5) == 5


def test_eq_non_constant_not_equal_to_scalar():
    assert Polynomial(1, 2) != 1


def test_eq_with_unrelated_type_does_not_raise():
    assert (Polynomial(1, 2) == "hello") is False


def test_hash_consistent_with_eq_for_polys():
    assert hash(Polynomial(1, 2, 3)) == hash(Polynomial(1, 2, 3, 0))


def test_hash_consistent_with_scalar_equality():
    assert hash(Polynomial(5)) == hash(5)


# ---------- Arithmetic: Polynomial with Polynomial ----------

def test_add_different_lengths():
    assert Polynomial(1, 2) + Polynomial(3, 4, 5) == Polynomial(4, 6, 5)


def test_add_trims_result():
    # (1 + 2x) + (3 - 2x) = 4
    assert Polynomial(1, 2) + Polynomial(3, -2) == Polynomial(4)


def test_sub_polynomials():
    assert Polynomial(5, 7) - Polynomial(2, 3) == Polynomial(3, 4)


def test_mul_polynomials():
    # (1 + x) * (1 + x) = 1 + 2x + x^2
    assert Polynomial(1, 1) * Polynomial(1, 1) == Polynomial(1, 2, 1)


def test_mul_by_zero_poly_is_zero():
    assert Polynomial(1, 2, 3) * Polynomial() == Polynomial()


# ---------- Arithmetic: Polynomial with scalar (both orders) ----------

def test_add_scalar_right():
    assert Polynomial(1, 2) + 5 == Polynomial(6, 2)


def test_add_scalar_left():
    assert 5 + Polynomial(1, 2) == Polynomial(6, 2)


def test_sub_scalar_left():
    # 5 - (1 + 2x) = 4 - 2x  (non-commutative — tests __rsub__ correctness)
    assert 5 - Polynomial(1, 2) == Polynomial(4, -2)


def test_mul_scalar_left():
    assert 2 * Polynomial(1, 2, 3) == Polynomial(2, 4, 6)


# ---------- Negation ----------

def test_neg_flips_all_signs():
    assert -Polynomial(1, -2, 3) == Polynomial(-1, 2, -3)


# ---------- Evaluation (__call__) ----------

def test_call_quadratic():
    # p(x) = 1 + 2x + 3x^2; p(2) = 1 + 4 + 12 = 17
    assert Polynomial(1, 2, 3)(2) == 17


def test_call_zero_poly():
    assert Polynomial()(42) == 0


# ---------- Container protocol ----------

def test_iter_yields_coefficients_low_to_high():
    assert list(Polynomial(1, 2, 3)) == [1, 2, 3]


def test_getitem_in_range():
    p = Polynomial(1, 2, 3)
    assert p[0] == 1
    assert p[2] == 3


def test_getitem_beyond_degree_returns_zero():
    assert Polynomial(1, 2, 3)[5] == 0


def test_getitem_negative_index_raises():
    p = Polynomial(1, 2, 3)
    try:
        _ = p[-1]
    except IndexError:
        return
    assert False, "expected IndexError for negative index"


# ---------- Derivative ----------

def test_derivative_quadratic():
    # d/dx (1 + 2x + 3x^2) = 2 + 6x
    assert Polynomial(1, 2, 3).derivative() == Polynomial(2, 6)


def test_derivative_of_constant_is_zero():
    assert Polynomial(5).derivative() == Polynomial()


# ---------- Integration ----------

def test_sum_of_polynomials_with_start():
    total = sum([Polynomial(1, 0), Polynomial(0, 1)], start=Polynomial())
    assert total == Polynomial(1, 1)


def test_poly_in_set_deduplicates():
    s = {Polynomial(1, 2), Polynomial(1, 2), Polynomial(1, 2, 0)}
    assert len(s) == 1
