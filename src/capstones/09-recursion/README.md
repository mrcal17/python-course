# Module 9 Capstone: `ExprTree`

## Goal

Build a small recursive evaluator for arithmetic expression trees. An expression tree is a nested tuple: `("+", ("*", 2, 3), ("-", 10, 4))` represents `(2 * 3) + (10 - 4) = 12`. You will implement six operations on such trees — `evaluate`, `variables`, `substitute`, `depth`, `pretty`, and `simplify` — each of them naturally recursive. By the end you'll have a tiny "algebra engine" that can plug in values for variables, simplify constant sub-expressions, and format trees back to parenthesized strings.

## Why it matters

Expression trees are the canonical case for recursion: the *data* is recursive (a sub-expression is itself an expression), so the *code* is recursive (each function handles the two base cases — a number or a variable name — and the recursive case where the node is an operator with operand sub-trees). This capstone exercises every idea from the module: clean base/recursive structure, tree-shaped recursion (where recursion wins), and the memoization/structure discipline needed to keep deeply nested trees tractable.

Real systems use this exact shape: calculator REPLs, spreadsheet formula engines, SQL query planners, symbolic math libraries, and the ASTs Python itself compiles to. Writing one by hand makes the rest less mysterious.

## Tree format

A tree is one of:

- a number (`int` or `float`) — a numeric leaf.
- a string — a variable name (a leaf to be resolved against an environment).
- a tuple `(op, a, b)` — a binary operation on two sub-trees.
- a tuple `(op, a)` — a unary operation on one sub-tree.

Supported operators:

| Operator   | Arity    | Meaning             |
| ---------- | -------- | ------------------- |
| `"+"`      | binary   | addition            |
| `"-"`      | binary   | subtraction         |
| `"*"`      | binary   | multiplication      |
| `"/"`      | binary   | true division       |
| `"**"`     | binary   | exponentiation      |
| `"-"`      | unary    | negation (one arg)  |

A unary `"-"` is disambiguated from binary `"-"` by tuple length: `("-", x)` is unary, `("-", x, y)` is binary.

Examples:

```python
42                                   # constant 42
"x"                                  # variable x
("+", 2, 3)                          # 2 + 3 = 5
("-", ("+", 1, 2))                   # -(1 + 2) = -3
("**", 2, 10)                        # 2 ** 10 = 1024
("+", ("*", "x", 2), "y")            # 2x + y
```

## Required API

Implement the following six functions:

- **`evaluate(tree, env=None) -> int | float`**
  Recursively compute the numeric value of `tree`. `env` is an optional `dict[str, int | float]` mapping variable names to values. If the tree contains a variable name not in `env`, raise `NameError` with a message containing the variable name. If a division by zero occurs, raise `ZeroDivisionError`.

- **`variables(tree) -> set[str]`**
  Return the set of all variable names appearing anywhere in `tree`. A tree with no variables returns the empty set.

- **`substitute(tree, env) -> tree`**
  Return a *new* tree with every variable appearing in `env` replaced by its numeric value. Variables not present in `env` are left as variable leaves. Do not mutate the input tree.

- **`depth(tree) -> int`**
  Return the recursion depth of the tree. A leaf (number or variable) is depth 1. An operator node is `1 + max(depth(child) for each child)`.

- **`pretty(tree) -> str`**
  Return a parenthesized string representation. Numbers render as `str(n)`, variables as their name, binary ops as `"(<left> <op> <right>)"`, unary minus as `"(-<operand>)"`. Precedence is not tracked — *every* binary op gets parentheses — which is ugly but unambiguous.

- **`simplify(tree) -> tree`**
  Return a new tree in which every fully-numeric sub-expression has been constant-folded. `("+", 2, 3)` becomes `5`. `("+", "x", ("*", 2, 3))` becomes `("+", "x", 6)`. Recurse on children *first*, then check whether the resulting operand(s) are numeric and, if so, apply the operation. Variable-bearing expressions are left unchanged (apart from any folding of their numeric sub-parts). Do not mutate the input tree.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- One test checks that your implementation handles a tree of depth 20 instantly. A naive implementation of `evaluate` does not blow up, but a naive implementation of a helper that *doesn't* share subtree work might. In practice, `evaluate` on a DAG-shaped expression (the same sub-expression appearing in many places) is where memoization helps most — the test deliberately constructs one. Memoize `evaluate` on tree identity (or skip memoization and just write clean recursion; depth 20 is fine either way).

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — what are the three cases of a tree?</summary>

Every recursive tree function has the same shape:

```python
def f(tree):
    if isinstance(tree, (int, float)):
        return ...  # numeric leaf
    if isinstance(tree, str):
        return ...  # variable leaf
    # tree is a tuple — an operator node
    ...
```

Get this dispatch right once, and all six functions use the same skeleton.

</details>

<details>
<summary>Hint 2 — binary vs unary minus</summary>

Look at `len(tree)`. A tuple of length 3 is `(op, a, b)` — binary. A tuple of length 2 is `(op, a)` — unary. You only need to distinguish the two for `"-"` (the only unary op supported), so a safe pattern is:

```python
op, *args = tree
if len(args) == 1:
    # unary
else:
    # binary
```

</details>

<details>
<summary>Hint 3 — a dispatch table for evaluate</summary>

Instead of `if op == "+": ... elif op == "-": ...`, consider a dict mapping op strings to functions (`operator.add`, `operator.sub`, `operator.mul`, `operator.truediv`, `operator.pow`, `operator.neg`). The body of `evaluate` then becomes one lookup and a call. Cleaner, and adds new operators in one line.

</details>

<details>
<summary>Hint 4 — why the depth-20 test is mostly a test of not-being-stupid</summary>

The test builds a deeply nested tree of the form `((1 + (1 + (1 + ...)))` with depth 20. Straightforward recursion on a real tree of depth 20 is fine — depth is well under the recursion limit, and each node is visited once. The test catches implementations that accidentally blow up — for example, a `simplify` that calls `pretty` and then reparses it (don't), or one that walks the tree multiple times for the same work. If your functions each walk the tree *once*, you'll pass easily.

</details>

<details>
<summary>Hint 5 — immutability of trees</summary>

Tuples are immutable, so you can't mutate a tree. `substitute` and `simplify` must return *new* tuples. Build them with a constructor call: `("+", new_left, new_right)`. Don't worry about sharing sub-trees between the input and output — tuples are immutable, so sharing is safe.

</details>

## Reference

See the lecture sections for concept refreshers: `../../src/content/modules/09-recursion/`
