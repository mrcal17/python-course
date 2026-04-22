# Module 1 Capstone: `Vector2D`

## Goal

Build a 2D vector class that behaves like a first-class Python citizen. By the end of this exercise, `Vector2D` instances will support arithmetic, equality, hashing, iteration, truthiness, and pretty-printing — all through Python's data model (the "dunder" protocols). You will not add any external behavior or helper methods beyond those listed; the point is that a handful of well-chosen dunders is enough to make a value type feel built-in.

## Why it matters

Implementing these dunders is what makes your objects feel *native* to Python. When `__eq__` and `__hash__` are defined consistently, your vectors drop into sets and dicts without ceremony. When `__iter__` is defined, tuple unpacking and `list(v)` just work. When `__add__`, `__sub__`, `__mul__`, and `__neg__` are defined, your vectors compose with Python's operators the same way `int` and `float` do. This is the difference between a class that *holds* data and a class that *is* a value. Every standard-library type you use daily — `datetime`, `Path`, `Decimal`, `Fraction` — is built this way.

## Required dunders

Implement each of the following on `Vector2D`:

- `__init__(x: float, y: float)` — store components as `self.x` and `self.y`.
- `__repr__` — unambiguous, ideally eval-able, e.g. `Vector2D(3.0, 4.0)`.
- `__str__` — human-readable, e.g. `(3.0, 4.0)`.
- `__eq__` — equal by component values (same `x` and same `y`).
- `__hash__` — consistent with `__eq__` (equal vectors must hash to the same value).
- `__abs__` — L2 magnitude: `sqrt(x**2 + y**2)`.
- `__bool__` — `False` iff both components are 0, so `bool(Vector2D(0, 0)) == False`.
- `__add__` — vector + vector, componentwise.
- `__sub__` — vector - vector, componentwise.
- `__mul__` — vector * scalar, e.g. `v * 3`. Scalar on the right only.
- `__neg__` — unary negation: `-v` flips the sign of both components.
- `__iter__` — yields `x` then `y`, enabling unpacking (`x, y = v`) and `list(v) == [v.x, v.y]`.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — what does "eval-able repr" imply about the format?</summary>

If `eval(repr(v)) == v` must hold, then `repr(v)` has to be a string that, when executed as Python code in a context where `Vector2D` is defined, reconstructs the same vector. That forces the shape of the output string — think about how you'd *write the constructor call by hand*.

</details>

<details>
<summary>Hint 2 — hashing a pair of fields</summary>

For `__hash__` with two fields, `hash((self.x, self.y))` is both correct and idiomatic. Tuples hash by combining their elements' hashes, so equal `(x, y)` pairs hash identically — which is exactly the invariant `__hash__` must uphold with `__eq__`.

</details>

<details>
<summary>Hint 3 — the cleanest `__iter__`</summary>

A generator is the cleanest way: `yield self.x; yield self.y`. You do not need to return an iterator object by hand — Python treats any generator function as one.

</details>

<details>
<summary>Hint 4 — scalar-only multiplication and `NotImplemented`</summary>

Do not support `__mul__` with another `Vector2D` in this exercise — only `v * scalar`. If the other operand is the wrong type (e.g. a string, or another vector), **return `NotImplemented`** rather than raising. That's the cooperative protocol: returning `NotImplemented` lets Python try the reflected operation on the other operand before giving up with `TypeError`. Same advice applies to `__eq__`, `__add__`, and `__sub__` when they receive a type they don't understand.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
