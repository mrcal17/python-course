from __future__ import annotations


# A "tree" is:
#   - an int or float (numeric leaf), or
#   - a str (variable leaf), or
#   - a tuple (op, a, b)   for binary ops: "+", "-", "*", "/", "**"
#   - a tuple (op, a)      for unary "-"


def evaluate(tree, env: dict | None = None) -> int | float:
    """Recursively evaluate the expression tree.

    `env` maps variable names to numeric values. Raises NameError if the
    tree references a variable not in `env`, and ZeroDivisionError if a
    "/" operation divides by zero.
    """
    raise NotImplementedError


def variables(tree) -> set[str]:
    """Return the set of variable names used anywhere in the tree."""
    raise NotImplementedError


def substitute(tree, env: dict):
    """Return a new tree with variables in `env` replaced by their values.

    Variables not in `env` are left as variable leaves. Does not mutate
    the input tree.
    """
    raise NotImplementedError


def depth(tree) -> int:
    """Return the recursion depth of the tree.

    A leaf (number or variable) has depth 1. An operator node has depth
    1 + max(depth of its children).
    """
    raise NotImplementedError


def pretty(tree) -> str:
    """Return a fully parenthesized string form.

    Numbers render as str(n), variables as their name. Binary ops render
    as "(<left> <op> <right>)". Unary minus renders as "(-<operand>)".
    """
    raise NotImplementedError


def simplify(tree):
    """Constant-fold numeric sub-expressions.

    Recurse on children first. If all operands are numeric, compute the
    result and replace the sub-tree with it. Variable-bearing expressions
    stay as operator nodes. Does not mutate the input tree.
    """
    raise NotImplementedError
