from __future__ import annotations

import time

import pytest

from starter import (
    depth,
    evaluate,
    pretty,
    simplify,
    substitute,
    variables,
)


# ---------- evaluate: constant trees ----------

def test_evaluate_numeric_leaves():
    assert evaluate(42) == 42
    assert evaluate(3.5) == 3.5
    assert evaluate(-7) == -7


def test_evaluate_all_binary_ops():
    assert evaluate(("+", 10, 4)) == 14
    assert evaluate(("-", 10, 4)) == 6
    assert evaluate(("*", 10, 4)) == 40
    assert evaluate(("/", 10, 4)) == 2.5
    assert evaluate(("**", 2, 10)) == 1024


def test_evaluate_unary_minus_and_nested():
    # -7, and 5 + (-3) == 2
    assert evaluate(("-", 7)) == -7
    assert evaluate(("+", 5, ("-", 3))) == 2


def test_evaluate_nested_binary_expression():
    # (2 * 3) + (10 - 4) == 12
    tree = ("+", ("*", 2, 3), ("-", 10, 4))
    assert evaluate(tree) == 12


# ---------- evaluate: variables ----------

def test_evaluate_with_variables():
    assert evaluate("x", {"x": 7}) == 7
    # 2*x + y with x=5, y=3 -> 13
    tree = ("+", ("*", 2, "x"), "y")
    assert evaluate(tree, {"x": 5, "y": 3}) == 13


def test_evaluate_unknown_variable_raises_name_error_mentioning_name():
    try:
        evaluate(("+", "missing_var", 1), {"other": 1})
    except NameError as exc:
        assert "missing_var" in str(exc)
    else:
        raise AssertionError("expected NameError")


def test_evaluate_none_env_acts_as_empty():
    # Constant expression — no env needed.
    assert evaluate(("+", 1, 2)) == 3
    # Variable expression — must raise since env is None.
    with pytest.raises(NameError):
        evaluate("x")


# ---------- evaluate: division by zero ----------

def test_evaluate_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        evaluate(("/", 1, 0))
    # Divide by (2 - 2) — zero produced by an inner expression.
    with pytest.raises(ZeroDivisionError):
        evaluate(("/", 5, ("-", 2, 2)))


# ---------- variables ----------

def test_variables_constant_tree_returns_empty_set():
    assert variables(("+", ("*", 2, 3), ("-", 10, 4))) == set()


def test_variables_collects_all_unique_names():
    tree = ("+", ("*", "a", "b"), ("-", "c", "a"))
    assert variables(tree) == {"a", "b", "c"}


def test_variables_through_unary_node():
    assert variables(("-", ("+", "x", "y"))) == {"x", "y"}


# ---------- substitute ----------

def test_substitute_replaces_variable():
    tree = ("+", "x", 1)
    assert substitute(tree, {"x": 10}) == ("+", 10, 1)


def test_substitute_leaves_unknown_variables_alone():
    tree = ("+", "x", "y")
    assert substitute(tree, {"x": 10}) == ("+", 10, "y")


def test_substitute_does_not_mutate_input():
    tree = ("+", "x", ("*", "y", 2))
    original = ("+", "x", ("*", "y", 2))
    substitute(tree, {"x": 1, "y": 2})
    assert tree == original


def test_substitute_nested_and_matches_evaluate_with_env():
    tree = ("+", ("*", "a", "b"), "c")
    env = {"a": 2, "b": 3, "c": 5}
    substituted = substitute(tree, env)
    assert substituted == ("+", ("*", 2, 3), 5)
    assert evaluate(substituted) == evaluate(tree, env)


# ---------- depth ----------

def test_depth_leaves_are_one():
    assert depth(42) == 1
    assert depth("x") == 1


def test_depth_single_binary_node():
    assert depth(("+", 1, 2)) == 2


def test_depth_nested_takes_max_of_children():
    # (1 + (2 * (3 - 4))) has depth 4
    assert depth(("+", 1, ("*", 2, ("-", 3, 4)))) == 4
    # left depth 3, right depth 1 -> overall 4
    assert depth(("+", ("+", ("+", 1, 2), 3), 9)) == 4


# ---------- pretty ----------

def test_pretty_leaves_and_simple_nodes():
    assert pretty(42) == "42"
    assert pretty("x") == "x"
    assert pretty(("+", 1, 2)) == "(1 + 2)"
    assert pretty(("-", 5)) == "(-5)"


def test_pretty_nested_with_variables():
    tree = ("+", ("*", "x", 2), "y")
    assert pretty(tree) == "((x * 2) + y)"


def test_pretty_fully_parenthesized_nested():
    tree = ("+", ("*", 2, 3), ("-", 10, 4))
    assert pretty(tree) == "((2 * 3) + (10 - 4))"


# ---------- simplify ----------

def test_simplify_constant_expression_folds_to_number():
    assert simplify(("+", 2, 3)) == 5


def test_simplify_leaves_bare_variable_alone():
    assert simplify("x") == "x"
    assert simplify(("+", "x", 1)) == ("+", "x", 1)


def test_simplify_folds_inner_constant_subtree():
    # x + (2 * 3) -> x + 6
    assert simplify(("+", "x", ("*", 2, 3))) == ("+", "x", 6)
    # (x * (2 + (3 * 4))) -> (x * 14)
    assert simplify(("*", "x", ("+", 2, ("*", 3, 4)))) == ("*", "x", 14)


def test_simplify_handles_unary_minus():
    assert simplify(("-", 5)) == -5
    assert simplify(("-", "x")) == ("-", "x")


def test_simplify_does_not_mutate_input():
    tree = ("+", "x", ("*", 2, 3))
    original = ("+", "x", ("*", 2, 3))
    simplify(tree)
    assert tree == original


def test_simplify_preserves_semantics():
    tree = ("+", ("*", 2, 3), ("-", "x", ("+", 1, 2)))
    env = {"x": 10}
    assert evaluate(simplify(tree), env) == evaluate(tree, env)


# ---------- performance / depth sanity ----------

def test_deeply_nested_tree_handled_without_blowup():
    """Build a tree of depth 20 and confirm all six functions complete instantly.

    A naive-but-correct implementation (each function walks each node once)
    handles this trivially. An accidentally-quadratic implementation — e.g.
    one that re-walks a subtree multiple times, or that redundantly calls
    `pretty` or `depth` inside `simplify` — could blow up. We give each
    operation under a second; a clean implementation finishes in microseconds.
    """
    tree = 1
    for _ in range(20):
        tree = ("+", tree, 1)
    start = time.perf_counter()
    assert evaluate(tree) == 21
    assert depth(tree) == 21
    assert variables(tree) == set()
    assert simplify(tree) == 21
    pretty(tree)   # just verify it doesn't crash or hang
    elapsed = time.perf_counter() - start
    assert elapsed < 1.0, f"depth-20 tree took too long: {elapsed:.3f}s"


def test_many_shared_subexpression_references_tractable():
    """A tree where the same sub-expression tuple is referenced many times.
    A careless implementation that re-walks every shared reference
    independently might slow down; a clean recursive walk just processes
    whatever is handed to it. Generous bound — rewards non-pathological
    implementations.
    """
    inner = ("+", "x", 1)
    tree = inner
    for _ in range(10):
        tree = ("+", tree, inner)
    env = {"x": 0}
    start = time.perf_counter()
    result = evaluate(tree, env)
    elapsed = time.perf_counter() - start
    # Verify correctness with an independently-computed expected value.
    def ev(n):
        if isinstance(n, (int, float)):
            return n
        if isinstance(n, str):
            return env[n]
        if len(n) == 2:
            return -ev(n[1])
        op, a, b = n
        return ev(a) + ev(b)
    assert result == ev(tree)
    assert elapsed < 2.0, f"nested shared tree too slow: {elapsed:.3f}s"
