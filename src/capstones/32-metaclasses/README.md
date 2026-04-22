# Module 32 Capstone: `MiniEnum`

## Goal

Build a tiny enum library — `MiniEnum` — implemented via a custom metaclass. By the end of this exercise you will have written about thirty lines of code that, between them, touch every metaclass hook that matters: `__new__` (to reshape the class body), `__call__` (to block direct instantiation), `__iter__`, `__len__`, and `__contains__` on the metaclass (to make the class itself iterable, sized, and contain-able).

Usage shape:

```python
class Color(MiniEnum):
    RED = 1
    GREEN = 2
    BLUE = 3

Color.RED          # <Color.RED: 1>  -- a MiniEnum instance
Color.RED.name     # "RED"
Color.RED.value    # 1
Color.RED is Color.RED                  # True — members are singletons
list(Color)        # [Color.RED, Color.GREEN, Color.BLUE]  (definition order)
len(Color)         # 3
Color.RED in Color # True
Color.from_value(1) is Color.RED         # True — reverse lookup
Color()            # TypeError — cannot instantiate an enum directly
repr(Color.RED)    # "Color.RED"
```

Duplicate values must be rejected at **class-define time**, not at first access:

```python
class Bad(MiniEnum):
    A = 1
    B = 1        # ValueError raised by the metaclass during class creation
```

## Why it matters

This is a skeleton of `enum.Enum` — the canonical example of a metaclass that really is the right tool. You will see, concretely, why `__init_subclass__` can't do this job: you need to reach into the class body, pop the uppercase `NAME = value` assignments out of the namespace, substitute instances of the class in their place, and do it all before the class is finalized. Writing a small version makes the whole pattern legible — and next time you read the `enum` module in the stdlib, every line will look familiar.

## Required API

Implement one class, `MiniEnum`, plus its metaclass, in `starter.py`.

- `MiniEnum` base class — instances have `.name` (a string) and `.value` (any hashable value).
- Members are **singletons**: the same instance is returned every time you look up `Color.RED`.
- Definition order is preserved: `list(Color)` yields members in the order they appeared in the class body.
- `len(Color)` returns the number of members.
- `member in Color` works for both `MiniEnum` members and arbitrary other objects (the latter returns `False`, not an error).
- `Color.from_value(1)` returns the member whose `value` equals `1`; raises `ValueError` if no member matches.
- `repr(Color.RED)` is the string `"Color.RED"` (class name + `.` + member name).
- Calling a `MiniEnum` subclass directly (`Color()`, `Color(1)`) raises `TypeError`.
- Duplicate values in the class body raise `ValueError` at class-define time.
- Only **uppercase** names in the class body are treated as members. Lowercase names, dunders, and methods are left alone.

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
<summary>Hint 1 — where does the logic go?</summary>

Write a metaclass `MiniEnumMeta(type)` with a `__new__`. That's where you walk the incoming `namespace` dict, pull out the uppercase entries, and replace them with instances of the class you're about to build.

The tricky ordering is: you need the class to exist before you can create instances of it. So: (1) strip the uppercase assignments out of the namespace into a list of `(name, value)` pairs, (2) build the class with `super().__new__(...)`, (3) now that the class exists, create a `MiniEnum` instance for each `(name, value)` pair and set it as a class attribute.

</details>

<details>
<summary>Hint 2 — how to detect "this is the base MiniEnum, don't process members"</summary>

When `class MiniEnum: ...` itself is being built, its bases are `(object,)` (or empty), and its body has no uppercase assignments. When `class Color(MiniEnum):` is being built, its bases contain `MiniEnum`. Check whether any base is a `MiniEnum` subclass — or more simply, whether the class being built has any uppercase names in its namespace. The simplest guard: if the bases are `(object,)` (the base `MiniEnum` case), skip member processing entirely.

</details>

<details>
<summary>Hint 3 — blocking direct instantiation</summary>

Override `__call__` on the metaclass. When someone writes `Color()` or `Color(1)`, Python calls `type(Color).__call__(Color, ...)`, which by default would invoke `Color.__new__` and `Color.__init__`. Intercept it and raise `TypeError`.

Subtle point: the metaclass's own `__new__` *does* need to construct members — and it needs instances of `Color` to do so. The trick is to bypass the blocked `__call__`: use `object.__new__(cls)` directly to create the instance, then set `.name` and `.value` manually. That sidesteps the `TypeError` guard.

</details>

<details>
<summary>Hint 4 — iteration, length, containment on the class itself</summary>

`list(Color)` asks `Color` to be iterable — which means *the class* `Color` needs `__iter__`. Dunders on a class's type are dunders on the *metaclass*. So `MiniEnumMeta` defines `__iter__`, `__len__`, `__contains__`, and they operate on a list of members stored on the class (e.g. `cls._members`).

Store the members in a list (preserves order) or a dict (enables `from_value` lookup) on each class, inside the metaclass's `__new__`. The standard library's `enum.Enum` uses both.

</details>

<details>
<summary>Hint 5 — duplicate value detection</summary>

While walking the namespace in `__new__`, collect the values as you go and check for duplicates. A `dict[value -> name]` does it in one pass: if you encounter a value already in the dict, raise `ValueError(f"duplicate value {value!r} for {name} (already assigned to {existing})")`. Do this *before* building the class so the failure is as close to the mistake as possible.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
