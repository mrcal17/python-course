# Module 11 Capstone: `Singleton`

## Goal

Build a `Singleton` base class that, when subclassed, makes every subclass a singleton: exactly one instance exists per subclass, and every construction call returns that same instance. The capstone exercises every concept from the module — `__new__` vs `__init__`, `__slots__`, `classmethod`, class-vs-instance attributes, and a little name-mangling — inside a single, tightly controlled class.

You will also build a worked `Config` subclass that demonstrates the `Singleton` base being used in anger.

## Why it matters

Singletons are one of the rare cases where you genuinely want to override `__new__`. Done correctly, a `Singleton` base lets any number of subclasses opt in to singleton semantics with no boilerplate — just `class MyThing(Singleton): ...` and you're done. Done incorrectly (and most DIY versions are), you end up with `__init__` clobbering state on every call, subclasses sharing instances they shouldn't, and test isolation that requires restarting the interpreter between runs. Writing it right forces you to be precise about exactly when `__new__` fires, when `__init__` fires, and where per-subclass state should live.

The `reset_instance()` classmethod is what makes a singleton testable. Without it, each test pollutes every subsequent test's singleton state, and you end up with the classic "tests pass individually, fail when run together" bug.

## Required behavior

Implement `Singleton` with the following behavior:

- **Exactly one instance per subclass.** `Foo()`, `Foo()`, `Foo()` all return the same object. `Bar()` (a different subclass) returns a *different* object, not the same one as `Foo`'s.
- **`__init__` runs only the first time** a subclass is constructed. Subsequent `Foo()` calls must **not** re-run subclass `__init__` logic, or the singleton's state would be silently reset on every access.
- **`reset_instance()`** is a `@classmethod` that clears the cached instance for *that specific subclass only*, so the next `Foo()` call creates a fresh one. `Foo.reset_instance()` must not affect `Bar`'s cached instance.
- **`__slots__`** on the base, so the base itself doesn't accidentally carry a `__dict__`. Subclasses may or may not declare their own `__slots__` depending on whether they want to store attributes.
- **`super().__init__()`** inside a subclass must not trigger the singleton's `__init__`-guarding logic in a way that double-runs custom init.

## Required `Config` subclass

Implement `Config(Singleton)` with:

- Attributes `debug: bool` and `timeout: int`, set from `__init__` parameters with defaults `debug=False, timeout=30`.
- A `set(key, value)` method and a `get(key)` method for an internal overrides dict (which also must persist across `Config()` calls).
- Its own `__slots__` that lists `debug`, `timeout`, and the overrides dict.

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
<summary>Hint 1 — where does the per-subclass cache live?</summary>

You need a mapping from "the subclass" to "that subclass's cached instance." The natural home is a `dict` on the `Singleton` base itself: `_instances: dict[type, Singleton] = {}`. Keying by `cls` (the subclass) gives you per-subclass isolation. Resist the urge to put `_instance = None` on each subclass — that works, but requires every subclass to remember to declare it, and breaks if you subclass a subclass.

</details>

<details>
<summary>Hint 2 — guarding `__init__`</summary>

The trick: `__init__` runs every time the class is called, even if `__new__` returned a cached instance. You want subclass `__init__` logic to run *only once* per subclass instance. One clean way: set a sentinel attribute (e.g. `self._initialized = True`) at the end of `__new__` the first time, and guard `__init__` with `if getattr(self, '_initialized', False): return`. But remember — `__slots__` means the attribute must be in the slots list. Think carefully about where `_initialized` fits.

An alternative is to override `__init__` on `Singleton` itself to check a flag, and require subclasses to call `super().__init__()` — but that only helps if subclasses cooperate. The sentinel-attribute approach is more defensive.

</details>

<details>
<summary>Hint 3 — `reset_instance` as a classmethod</summary>

`reset_instance()` needs to know which subclass called it, so it must use `cls`. Remove the entry for `cls` from the instances dict (if present), and also reset whatever "already initialized" flag you used so the next `cls()` actually runs `__init__` again. `dict.pop(cls, None)` is convenient because it doesn't raise if the key is missing.

</details>

<details>
<summary>Hint 4 — `__slots__` and instance attributes</summary>

If you put `_initialized` or any other sentinel in the base's `__slots__`, every subclass inherits the slot. If a subclass then declares `__slots__ = ('_initialized', ...)` with the same name, you get a shadow-slot bug. The rule: declare a slot name in exactly one place in the hierarchy. Let the base own `_initialized`; subclasses only list their *own new* slots.

</details>

<details>
<summary>Hint 5 — why `Config()` twice must not reset `overrides`</summary>

This is the test that catches 90% of buggy singletons: construct, modify, reconstruct, check that modifications survived. If your `__init__` runs `self.overrides = {}` every time, a second `Config()` will silently wipe the first's state. The init-guard from Hint 2 is what prevents this. A useful mental model: `__new__` returns the *same object*; `__init__` is a method call on that object. If you wouldn't call `config.__init__()` manually to "reinitialize" your config, don't let Python do it implicitly.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/11-class-mechanics/`
