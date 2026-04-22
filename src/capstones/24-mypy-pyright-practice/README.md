# Module 24 Capstone: `fix_the_types`

## Goal

You are handed `broken.py` — a small library module with between 10 and 12 deliberate type errors. Your job is to produce `fixed.py` where:

- **Every type error is addressed.** You can correct the code, add a missing annotation, use `typing.cast`, insert an `isinstance` narrowing, or apply a **narrow** `# type: ignore[error-code]` — you choose per case, and the choice should match the shape of the error.
- **All runtime tests still pass.** The behavioral tests in `tests.py` exercise the functions and verify they return the right values. Breaking runtime behavior while fixing the types is not an acceptable solution.
- **No blanket escape hatches.** No bare `# type: ignore` (always include an error code). No function declared `-> Any` that used to have a real return type. No stripping off annotations that were correct.

## Why it matters

This is what the job actually looks like. You don't usually write typed code from scratch; you inherit a codebase with messy types, you run mypy (or pyright — or both), and you walk through its complaints one by one. Each complaint has a right answer: sometimes the code is wrong and you fix it, sometimes the annotation is wrong and you fix it, sometimes the shape is right but the checker can't see it and you narrow with `isinstance` or `cast`, and once in a while you acknowledge that the checker can't help on a particular line and you scope an ignore to the specific error code.

Doing this well is a taste question more than a tool question. The tool tells you where the problem is; deciding how to resolve it — fix, widen, narrow, ignore — is a judgment call every time. The capstone walks you through a dozen of these decisions in one sitting.

## The 10–12 bugs in `broken.py`

You don't need to memorize them — `tests.py` will tell you which categories are present — but the broad families are:

1. **Wrong value shape.** A function declared to accept `dict[str, int]` is actually passed a `list[int]` somewhere, or the body accidentally appends a `str` into a `list[int]`.
2. **Missing None handling.** A function returns `T | None` and a caller treats the result as `T` without narrowing.
3. **Wrong generic argument.** A type is parameterized with the wrong inner type (e.g. `list[int]` where it should be `list[str]`).
4. **Implicit Optional.** A parameter with `= None` default but declared non-optional — `no_implicit_optional` territory.
5. **Returning Any.** A function declared `-> int` actually returns `json.loads(...)` — `warn_return_any` territory.
6. **Parameterized `isinstance`.** Something like `isinstance(x, list[int])`, which is a runtime `TypeError` (parameterized generics can't be used with `isinstance`).
7. **Missing overload.** A function whose return type genuinely depends on input, currently typed with a loose union that forces callers to narrow.
8. **Stale / bare ignore.** A `# type: ignore` without an error code, either silencing nothing or hiding a real bug.
9. **Incorrect default type.** A mutable default argument mistyped as a different type.
10. **Non-matching `__eq__` signature.** A `__eq__` with a non-`object` annotation — technically legal but mypy flags it under strict mode because it breaks the Liskov signature.

Exact bugs may differ from the list above; trust `broken.py` and the tests. You are encouraged to run mypy or pyright against `broken.py` on your own machine; the course's in-browser sandbox doesn't ship those tools.

## What `tests.py` checks

Two flavors of test:

- **Behavioral** (roughly 18–20 of them). Construct the objects from `fixed.py`, call the functions, assert on return values. These also have to pass against `broken.py` — because the broken version is broken *in types only*, not in runtime behavior (except for one or two cases where a runtime bug coincides with the type bug, which the tests cover). The behavioral tests guard against you "fixing" the types by deleting functionality.
- **Inspection** (roughly 8–10 of them). Import `fixed.py` and check that the fix was shaped correctly — for example, that the return type annotation on `parse_config` is `Config` (a `TypedDict`) and not `Any`; that `find_or_default` has at least two `@overload` stubs; that no function is annotated `-> Any` that wasn't before; that every `# type: ignore` on a line in `fixed.py` includes an error code in brackets.

Because the course sandbox is Pyodide (no mypy, no pyright), the inspection tests verify structure rather than re-running the type checker. On your own machine, you can and should run mypy on `fixed.py` to confirm it's clean.

## Rules

- Python 3.12+.
- Standard library only.
- `fixed.py` must live in this directory.
- Do not modify `broken.py` or `tests.py`.
- `from __future__ import annotations` is allowed and encouraged.
- The public API surface of `fixed.py` must match `broken.py` — same function names, same exported classes. Callers importing from `fixed` should be able to replace `from broken import ...` with `from fixed import ...` with no changes.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

To verify your type fixes locally (not part of the course sandbox):

```
pip install mypy
mypy --strict fixed.py

# or pyright
npm install -g pyright
pyright fixed.py
```

`broken.py` will emit around a dozen errors; `fixed.py` should run clean under `--strict`.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — read the errors in order, one at a time</summary>

Don't try to read all 10–12 errors as a pile. Run mypy, pick the first error, understand it fully, fix it, re-run. Many errors cascade from one root cause — fixing one frequently eliminates three more. If you try to "fix everything at once" you'll end up second-guessing cascading complaints.

</details>

<details>
<summary>Hint 2 — the decision tree for each error</summary>

For every error, ask (in this order):

1. **Is the code wrong?** If yes, fix the code. This is the most common case.
2. **Is the annotation wrong?** If yes, fix the annotation — widen or correct it.
3. **Is the type right but unknowable from context?** Use `isinstance` narrowing (preferred, has a runtime effect) or `cast` (compile-time only, no runtime safety).
4. **Is this a genuine limitation (e.g. untyped third-party dependency)?** Use `# type: ignore[specific-code]`.

If you reach step 4 often, something is wrong with your approach — real-world type errors rarely need ignores for more than boundary issues.

</details>

<details>
<summary>Hint 3 — parameterized `isinstance` and what to use instead</summary>

`isinstance(x, list[int])` raises `TypeError` at runtime — you can't use parameterized generics with `isinstance`. The fix is either:

- Unparameterize: `isinstance(x, list)` — checks "is it a list?", ignores element type.
- Check elements too: `isinstance(x, list) and all(isinstance(e, int) for e in x)` — verifies "list of int" at runtime.
- Use a `TypeGuard` helper: define a function `def is_int_list(x: object) -> TypeGuard[list[int]]` that returns the conjunction above; callers then use `if is_int_list(x):` and the checker narrows for them.

Pick based on how much you trust the call site. For internal code, option 1 is often fine. For a public API boundary, option 2 or 3.

</details>

<details>
<summary>Hint 4 — `__eq__` has to accept `object`</summary>

If you write `def __eq__(self, other: MyClass) -> bool: ...`, mypy under `--strict` complains because this violates Liskov substitution: the base class's `__eq__` accepts `object`, and your override must accept at least that. The fix is `def __eq__(self, other: object) -> bool:` with an internal `isinstance` check that narrows to `MyClass` before comparing attributes.

```python
def __eq__(self, other: object) -> bool:
    if not isinstance(other, MyClass):
        return NotImplemented
    return self.x == other.x
```

</details>

<details>
<summary>Hint 5 — `warn_return_any` and `json.loads`</summary>

`json.loads` returns `Any`, so any function shaped like `def count(s: str) -> int: return json.loads(s)["count"]` has a `Returning Any from function declared to return int` issue. Two defensible fixes:

- Runtime validated: `value = json.loads(s)["count"]; assert isinstance(value, int); return value`. The assert raises if the data is malformed AND narrows for the checker.
- Blind cast: `return cast(int, json.loads(s)["count"])`. Silences the checker but gives no runtime safety — only appropriate when you've validated upstream.

For user-facing data (anything from the network, a file, or user input), pick the first.

</details>

<details>
<summary>Hint 6 — inspection tests expect specific shapes</summary>

A few inspection tests check for specific patterns: that `fixed.py` contains a `TypedDict` named `Config`, that a certain function has `@overload` stubs, that no function's return type annotation is `Any`. Read `tests.py` after you've taken a first pass — you'll see the exact shapes the tests check for, and you can fine-tune your fix to match.

Do not try to fake the inspection tests (e.g. by defining a `Config` that doesn't actually do anything). The inspection tests are meant to ratify that you chose the right *shape* for each fix, not to be fooled.

</details>

## Reference

See the module sections for concept refreshers — especially section 3 (common errors) and section 4 (escape hatches).
