# Module 13 Capstone: `Validated` descriptor system

## Goal

Build a small library of reusable, composable descriptors that validate field assignments on plain Python classes. By the end, you'll be able to write:

```python
class User:
    name = Positional(Typed(str), Pattern(r"^[A-Za-z ]+$"))
    age = Positional(Typed(int), Range(min=0, max=150))
    role = OneOf("admin", "user", "guest")
    id = ReadOnly(initial=None)

    def __init__(self, name, age, role, id):
        self.name = name
        self.age = age
        self.role = role
        self.id = id
```

...and every assignment (including the ones inside `__init__`) runs through the descriptor, raises on bad input, and stores per-instance state in the instance's `__dict__`. Adding a new validated field is one line.

## Why it matters

This is the factoring tool behind every serious data-class framework in Python — pydantic, attrs, dataclasses with validators, SQLAlchemy columns. They all ride on the descriptor protocol. Implementing `Validated` yourself makes the underlying mechanism concrete: `__set_name__` to learn your field name, `__get__`/`__set__` to intercept access, `instance.__dict__[self._name]` to store per-instance state without shared-state bugs, and small composition helpers like `Positional` that build bigger validators out of simpler ones. Once you've written it once, you'll spot the same pattern everywhere.

## Required descriptors

Implement each of the following in `starter.py`. All descriptors must:

- Use `__set_name__` to learn their attribute name at class-creation time.
- Store per-instance state in `instance.__dict__` keyed by `self._name` (or the equivalent). No shared state on the descriptor itself.
- Return `self` from `__get__` when `instance is None` (i.e. when accessed on the class).
- Raise the right exception type on validation failure (see each one below).

The descriptors:

- `Typed(expected_type, allow_none=False)` — on set, raise `TypeError` if the value is not an instance of `expected_type`. If `allow_none=True`, also accept `None`. Reading before first set raises `AttributeError` (not `KeyError`).
- `Range(min=None, max=None)` — on set, raise `ValueError` if the value is less than `min` (when `min is not None`) or greater than `max` (when `max is not None`). Does not type-check — `Range` only enforces ordering, so combine it with `Typed` when you want both.
- `Pattern(regex)` — on set, raise `ValueError` if `value` is a string that does not match `regex` (use `re.fullmatch`). Raise `TypeError` if `value` is not a string.
- `OneOf(*choices)` — on set, raise `ValueError` if `value not in choices`. `choices` is compared via `==`.
- `Positional(*descriptors)` — a composite: on set, run each descriptor's validation in order (logical AND — all must pass). Storage happens once, under `Positional`'s own name. Sub-descriptors do *not* each get their own `__dict__` slot; they are used only for their validation logic.
- `ReadOnly(initial=None)` — allows exactly one assignment per instance (typically in `__init__`). A second assignment raises `AttributeError`. Reading before the first set returns `initial` if given, otherwise raises `AttributeError`.

## Rules

- Python 3.12+.
- Standard library only. `re` for `Pattern`; nothing else beyond the language itself.
- `from __future__ import annotations` at the top of `starter.py`.
- Do not modify `tests.py`.
- Every descriptor must implement `__set_name__`. Per-instance state must live on the instance.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the shared-state trap</summary>

The descriptor lives on the *class*, so there's one descriptor per declared field shared across every instance of the owning class. If you store the value on `self` inside the descriptor (`self.value = v`), every instance will read and write the same slot. Always store on the instance, typically as `instance.__dict__[self._name] = value`.

This is the single most common bug when writing descriptors. If a test that expects `a.x == 1` and `b.x == 2` fails, this is almost certainly why.

</details>

<details>
<summary>Hint 2 — `__set_name__` gives you the field name</summary>

You don't have to pass the attribute name to the descriptor by hand. Python calls `__set_name__(self, owner, name)` once, at class creation, for every descriptor on the class body. Save `name` on `self` (e.g. `self._name = name`) and use it as your `__dict__` key.

</details>

<details>
<summary>Hint 3 — `__get__` when `instance is None`</summary>

Accessing the descriptor on the class (`User.name`) rather than an instance (`u.name`) passes `instance=None` to `__get__`. The convention is to return `self` in that case, so `User.name` gives you the descriptor object (useful for introspection). Also handle the "attribute never set on this instance" case gracefully — either return a default or raise `AttributeError` (not `KeyError`).

</details>

<details>
<summary>Hint 4 — `Positional` doesn't have its own storage</summary>

`Positional(Typed(str), Pattern(r"..."))` composes validators. When it runs `__set__`, it should walk through each sub-descriptor and call its validation logic — but the sub-descriptors should *not* each have their own entry in `instance.__dict__`. Only `Positional` stores the final value under its own name.

One clean way: factor validation out from storage. Give each descriptor a `_validate(value)` method that raises on bad input and returns `None` on success. `__set__` then calls `self._validate(value)` and writes to `instance.__dict__[self._name]`. `Positional.__set__` calls each sub-descriptor's `_validate` in turn, then stores the value once under its own name.

You'll also need to call `__set_name__` on each sub-descriptor so they have a `_name` attribute (even though `Positional` doesn't use their storage). The cleanest approach is to forward `__set_name__` from `Positional` to each child.

</details>

<details>
<summary>Hint 5 — `ReadOnly` and the "already set" check</summary>

`ReadOnly` needs to distinguish "never assigned" from "assigned once." A sentinel in the instance dict works: on the first `__set__`, check `self._name in instance.__dict__`; if it's there, the attribute has already been assigned, so raise `AttributeError`. Otherwise, write the value.

For the initial-value case: if the user passed `initial=` to the constructor, `__get__` returns `initial` when the instance has no stored value yet. If `initial` was not given, reading before first set raises `AttributeError`.

</details>

<details>
<summary>Hint 6 — `Pattern` and `re.fullmatch`</summary>

`re.fullmatch(regex, s)` requires the entire string to match (unlike `re.match`, which only requires a prefix). Compile the regex once in `__init__` (`self._regex = re.compile(regex)`) and use `self._regex.fullmatch(value)` in validation. Fail with `TypeError` for non-strings and `ValueError` for strings that don't match.

</details>

## Reference

See Module 13 sections 3–6 for the underlying concepts: descriptor protocol, writing descriptors, descriptors behind methods, and pitfalls.
