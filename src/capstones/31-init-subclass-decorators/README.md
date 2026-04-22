# Module 31 Capstone: Plugin Handler Dispatch System

## Goal

Build a plugin system where concrete handler classes auto-register themselves at class-creation time via `__init_subclass__`, look themselves up by string key, and fail fast on duplicate registrations. By the end, adding a new handler to the system requires only writing a `class` statement — no decorator, no manual `register(...)` call.

By the end, you will have:

- A `Handler` base class whose subclasses are auto-registered by a string `handles` key declared in the class header.
- A `Handler.dispatch(kind, payload)` classmethod that routes a payload to the right registered handler.
- A `Handler.registry` dict exposing the full map for debug/dump.
- Duplicate-key registration that raises at class-creation time (not at dispatch time).
- A `@validate_handler` class decorator that checks the subclass implements a `handle` method.
- A `Handler.unregister(kind)` classmethod for test isolation.
- Correct handling of abstract intermediate classes (a class in the hierarchy that doesn't declare `handles=` is not registered).

## Why it matters

The handler-registry pattern is one of the most common uses of `__init_subclass__` in production Python. Message brokers, ORMs, testing frameworks, serialization libraries, plugin systems — anywhere you have a family of types and need to dispatch by kind — all rely on some version of this. Doing it via `__init_subclass__` instead of decorators makes the registration *structural*: you can't write a subclass and forget to register it, because inheriting from `Handler` with a `handles=` kwarg *is* being registered. Duplicate keys are caught at import time with a clear error rather than silently clobbering each other. That's the shift the module was about — from "remember to decorate each subclass" to "the language guarantees every subclass is registered exactly once."

## Required API

Implement the following in `starter.py`:

### `Handler`

A base class that auto-registers concrete subclasses.

- `Handler.registry: dict[str, type]` — class-level dict mapping `handles` key to the registered subclass. Starts empty.
- `__init_subclass__(cls, *, handles=None, **kwargs)` — called automatically when a subclass is declared.
  - Must call `super().__init_subclass__(**kwargs)` first (cooperative).
  - If `handles is None`, the subclass is an abstract intermediate — do NOT register it, just return.
  - If `handles` is already in `Handler.registry`, raise `ValueError` with a message naming both the duplicate key and the previously registered class. The error must be raised during the `class` statement itself, not later.
  - Otherwise, store `cls` under `handles` in `Handler.registry` and set `cls.handles = handles`.
- `Handler.dispatch(kind: str, payload)` — classmethod. Look up `kind` in `Handler.registry`, instantiate the handler with no arguments, and return the result of `handler.handle(payload)`. If `kind` is not in the registry, raise `KeyError` with a message listing the unknown key.
- `Handler.unregister(cls_or_kind)` — classmethod. Accepts a string key; removes it from the registry. If the key is not present, raise `KeyError`. Intended for test isolation — after a test that creates a throwaway handler, call `Handler.unregister("kind")` to clean up.

### `@validate_handler`

A class decorator that checks the decorated class defines a `handle` method.

- If the class does not define `handle` (or inherit one), raise `TypeError` with a message naming the class.
- The check must happen when the decorator runs — i.e. during class creation — so that a malformed handler fails at import time, not at dispatch time.
- The decorator returns the class unchanged (or the same class, mutated in place — your choice, but do not wrap it).

### Rules

- Python 3.12+.
- Standard library only.
- `__init_subclass__` must accept and forward unused `**kwargs` via `super()`.
- Duplicate `handles` must raise during the second `class` statement's execution — tests rely on this.
- A subclass that omits `handles=` is abstract and is NOT registered.
- `@validate_handler` and `__init_subclass__` are independent tools in this capstone — the tests exercise each separately. You do not need to call `validate_handler` from inside `__init_subclass__`.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it through the course runner (which discovers top-level `def test_*` functions).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the shape of `__init_subclass__`</summary>

```python
class Handler:
    registry: dict[str, type] = {}

    def __init_subclass__(cls, *, handles=None, **kwargs):
        super().__init_subclass__(**kwargs)
        if handles is None:
            return                   # abstract intermediate — skip registration
        if handles in Handler.registry:
            raise ValueError(...)
        Handler.registry[handles] = cls
        cls.handles = handles
```

Note the keyword-only `*, handles=None`: the `*` forces `handles` to be passed by name in the class header (`class X(Handler, handles="foo"):`), which matches PEP 487 style. The `**kwargs` catch-and-forward is cooperative-super discipline — another hook up the MRO might need its own kwargs.

</details>

<details>
<summary>Hint 2 — dispatch is a dict lookup + method call</summary>

```python
@classmethod
def dispatch(cls, kind, payload):
    try:
        handler_cls = cls.registry[kind]
    except KeyError:
        raise KeyError(f"no handler for kind={kind!r}; known: {sorted(cls.registry)}") from None
    return handler_cls().handle(payload)
```

Instantiate with no arguments — the tests write their handlers that way. If your design needs handler state, keep it in the class itself or add a factory pattern, but keep the default path zero-arg.

</details>

<details>
<summary>Hint 3 — `@validate_handler` is a plain function</summary>

```python
def validate_handler(cls):
    if not callable(getattr(cls, "handle", None)):
        raise TypeError(f"{cls.__name__} must define a callable `handle` method")
    return cls
```

`getattr(cls, 'handle', None)` handles the "not inherited, not defined" case cleanly. `callable(...)` confirms it's a method (not, say, a class-level string named `handle`).

</details>

<details>
<summary>Hint 4 — duplicates must raise during class creation</summary>

This is why the check goes in `__init_subclass__`, not in `dispatch`. When the second `class EmailHandler(Handler, handles="email"):` statement runs, Python calls `Handler.__init_subclass__(cls=<the new EmailHandler>, handles="email")`. If you raise at that moment, the second class is never finished being created, and the user sees an error at the line of the offending `class` statement. Catching it at dispatch would be too late — by then the registry might have been silently overwritten.

</details>

<details>
<summary>Hint 5 — abstract intermediate classes</summary>

Consider a hierarchy like:

```python
class Handler: ...               # base
class AsyncHandler(Handler): ...  # abstract — shared async-dispatch logic
class EmailHandler(AsyncHandler, handles="email"): ...   # concrete
```

`AsyncHandler` is a real Python class, but it shouldn't appear in the registry — it has no `handles` key, it's just a mixin-style intermediate. The `if handles is None: return` short-circuit at the top of `__init_subclass__` is what makes that case work. Without it, every abstract class in the chain would error out because they didn't declare `handles=`.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/31-init-subclass-decorators/`
