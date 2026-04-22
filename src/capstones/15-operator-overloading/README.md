# Module 15 Capstone: `Polynomial`

## Goal

Build a `Polynomial` class for dense polynomials in one variable, supporting arithmetic with both polynomials and scalars, evaluation at a point, iteration over coefficients, indexing, equality, hashing, and a pretty string form. By the end, a `Polynomial` instance will behave like a mathematical polynomial in code — you add them, multiply them, call them with an x value to evaluate, iterate their coefficients, and print them in a form that reads like the math.

## Why it matters

`Polynomial` is a compact crucible for every idea in this module. You'll implement `__add__` / `__sub__` / `__mul__` both for polynomials (homogeneous) and for scalars (heterogeneous) — which means you need `__radd__`, `__rsub__`, and `__rmul__` to handle `3 + p`, `3 - p`, `3 * p`. You'll return `NotImplemented` for unknown operand types. You'll define `__eq__` with cross-type comparison (a constant polynomial like `Polynomial(5)` equals the int `5`). You'll define `__hash__` consistent with `__eq__`. You'll implement `__call__` so `p(2.5)` evaluates the polynomial at `x = 2.5`. You'll implement `__len__`, `__getitem__`, and `__iter__` to make the polynomial behave like a sequence of coefficients. You'll write `__repr__` that round-trips through `eval` and a `__str__` that produces math-style output like `3x^2 + 2x + 1`.

If you make it through this one, the rest of Python's operator protocols are variations on the themes you practiced here.

## Representation

Coefficients are passed low-to-high in degree. `Polynomial(1, 2, 3)` represents:

```
1 + 2x + 3x^2
```

Trailing zero coefficients should be trimmed on construction so that `Polynomial(1, 2, 0, 0)` is equal to `Polynomial(1, 2)` and has degree 1.

The zero polynomial is `Polynomial()` (or `Polynomial(0)`, `Polynomial(0, 0, 0)`, etc., after trimming). Its degree is conventionally `-1` (this avoids the `-inf` special case). Its string form is `"0"`.

## Required methods

Implement the following on `Polynomial`:

- `__init__(*coeffs)` — accept any number of coefficients, low-to-high, trim trailing zeros.
- `__repr__` — eval-roundtrippable, e.g. `Polynomial(1, 2, 3)`. The zero polynomial is `Polynomial()`.
- `__str__` — math-pretty:
  - `Polynomial(1, 2, 3)` -> `"3x^2 + 2x + 1"` (high-to-low, skip coefficients of 0, omit the `1` coefficient on non-constant terms, omit the `x^0` and `x^1` exponents).
  - `Polynomial()` -> `"0"`.
  - Handle negative coefficients naturally: `Polynomial(1, -2)` -> `"-2x + 1"`.
- `__eq__` — equal if coefficients match after trimming. Also equal to an `int` or `float` if the polynomial is constant and equal to that scalar (so `Polynomial(5) == 5` is `True`, and `Polynomial(5, 0, 0) == 5` is `True`).
- `__hash__` — consistent with `__eq__`. Hint: a constant polynomial must hash the same as the scalar it equals.
- `__add__(other)` — add with a `Polynomial` or a scalar (int/float). Return `NotImplemented` for other types.
- `__radd__(other)` — for `scalar + poly`.
- `__sub__(other)` — same as `__add__` but subtraction.
- `__rsub__(other)` — for `scalar - poly`. Note: `a - b` is *not* commutative.
- `__mul__(other)` — multiply with a `Polynomial` or scalar.
- `__rmul__(other)` — for `scalar * poly` (multiplication is commutative).
- `__neg__` — return the negation.
- `__call__(x)` — evaluate at `x` using Horner's method.
- `__len__` — degree + 1, i.e. the number of coefficients after trimming. `len(Polynomial())` is 0.
- `__getitem__(i)` — return coefficient of `x^i`. For `i` within the stored coefficients, return it; for `i >= len(self)`, return 0 (a sensible extension of the truncated representation); for negative `i`, raise `IndexError`.
- `__iter__` — yield coefficients low-to-high.
- `degree()` — method returning the degree, `-1` for the zero polynomial.
- `derivative()` — return a new `Polynomial` representing the derivative.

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
<summary>Hint 1 — trimming trailing zeros on construction</summary>

Store coefficients as a tuple, not a list, after trimming. Immutability keeps `__hash__` honest. For trimming: walk backwards from the end and drop zeros. Remember the zero polynomial: an empty tuple is a valid internal representation.

</details>

<details>
<summary>Hint 2 — `__add__` with different-length polynomials</summary>

`Polynomial(1, 2) + Polynomial(3, 4, 5)` needs to handle the length mismatch. The cleanest approach is to zip with `itertools.zip_longest(fillvalue=0)` — every coefficient slot has a value, even where one polynomial ran out. Then re-trim the result, because adding `Polynomial(1, 2)` and `Polynomial(3, -2)` gives `(4, 0)`, which trims to `(4,)`.

</details>

<details>
<summary>Hint 3 — `__mul__` of two polynomials</summary>

Multiplication is convolution: the coefficient of `x^k` in the product is the sum of `a[i] * b[k-i]` for all valid `i`. If `a` has length `m` and `b` has length `n`, the product has length `m + n - 1` (before trimming). A double loop over indices writes this in a few lines. Don't forget to handle the zero polynomial (either operand empty): the product is the zero polynomial.

</details>

<details>
<summary>Hint 4 — scalar cross-type equality and hashing</summary>

For `Polynomial(5) == 5` to be `True`, `__eq__` needs to handle `int` and `float` operands. It's fine to check `len(self) <= 1` (the polynomial is constant or zero) and compare `self._coeffs[0]` (or 0 if empty) to the scalar. For hashing to stay consistent: a constant polynomial `Polynomial(n)` must hash to `hash(n)`. And the zero polynomial must hash to `hash(0)`. You can special-case these in `__hash__`. Non-constant polynomials can hash whatever you like (e.g. `hash(self._coeffs)`), as long as it's consistent with `__eq__` on other polynomials.

</details>

<details>
<summary>Hint 5 — Horner's method for `__call__`</summary>

Horner's method evaluates a polynomial with the minimum number of multiplications. For `a + bx + cx^2 + dx^3`, you rewrite as `a + x*(b + x*(c + x*d))` and compute inside-out. In code: start with the highest coefficient, then repeatedly multiply by x and add the next-lower coefficient. Iterate over coefficients in reverse (high to low). The zero polynomial evaluates to 0 at any x.

</details>

<details>
<summary>Hint 6 — `__str__` is fiddly; a term-by-term approach works</summary>

Build a list of term strings high-to-low, skipping coefficients that are 0. For each non-zero coefficient `c` at degree `d`:
- If `d == 0`, the term is `str(c)`.
- If `d == 1`, the term is `"x"` if `c == 1`, `"-x"` if `c == -1`, else `f"{c}x"`.
- If `d >= 2`, the same rules but with `"x^{d}"`.

Then join with `" + "` — but swap `" + -"` for `" - "` at the end for natural math formatting. Alternatively, emit `" + "` for positive coefficients after the first and `" - "` for negative, with the absolute value of the coefficient. Either works; the second is cleaner. Test against the tests.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
