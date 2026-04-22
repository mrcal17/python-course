# Module 16 Capstone: `ScopedConfig`

## Goal

Build a configuration system that supports **temporary overrides** via the context manager protocol. You give it a baseline dictionary of settings; callers can push scoped overrides with `with config.override(**kwargs):` that apply only within the block and are unwound automatically on exit — including on exception. Overrides nest arbitrarily deep, and exiting pops scopes in reverse order.

```python
config = ScopedConfig({"level": "info", "timeout": 30})

with config.override(level="debug"):
    assert config["level"] == "debug"
    with config.override(timeout=5):
        assert config["level"] == "debug"
        assert config["timeout"] == 5
    assert config["timeout"] == 30
assert config["level"] == "info"
```

This is the pattern behind pytest's `monkeypatch`, Django's `override_settings`, a thousand feature-flag toggles in tests, and the "temporarily change log level / sys.path / os.environ" utilities that live in every large codebase. Once you see how clean the `with`-based API is, you will want to use it for every "set X for this block only" situation you run into.

## Why it matters

Temporary configuration is everywhere in real code: tests override settings for a single test case, feature flags toggle behavior for a single request, logging levels get turned up for a noisy block. The three failure modes are always the same — forgetting to restore, restoring to the wrong value on early return or exception, and breaking nested overrides. Every one of those goes away when the API is a context manager, because `__exit__` is the guarantee Python gives you for free.

Implementing the pattern once, correctly, teaches you the shape of every other "scoped override" utility you'll encounter: save the previous state, install the new one, hand control back, and — no matter how control returns — restore. The capstone is small, but it's the same mechanism behind a huge class of real tools.

## Required behavior

Implement `ScopedConfig` in `starter.py` with:

- `ScopedConfig(base: dict)` — construct with an initial configuration. Store a copy of `base`; mutating the passed-in dict afterwards must not affect the config.
- `config[key]` — return the currently effective value for `key`. Raises `KeyError` if not set at any scope.
- `config.get(key, default=None)` — like `dict.get`: return the value, or `default` if not present.
- `key in config` — membership test against the currently effective keys.
- `iter(config)` — iterate over the currently effective keys (order is not specified, but no duplicates).
- `len(config)` — count of currently effective keys.
- `config.snapshot() -> dict` — return a plain dict (new, picklable, independent) of the currently effective configuration.
- `config.override(**kwargs)` — return a context manager. Inside the `with` block, the keys in `kwargs` take on the supplied values; on exit (clean or exceptional), the previous values are restored. Supports nested overrides; supports the sentinel `MISSING` to delete a key within a scope.
- `config.overriding(**kwargs)` — decorator form. `@config.overriding(level="debug")` on a function makes each call behave as if the body were wrapped in `with config.override(level="debug"):`.
- A module-level sentinel `MISSING` (imported from `starter`) — passing `config.override(key=MISSING)` deletes `key` for the duration of the block, restoring it (including truly re-adding it if deletion was the scope's effect) on exit.

### Constraints

- Python 3.12+, standard library only.
- `from __future__ import annotations` at the top of `starter.py`.
- `ScopedConfig` must be reentrant in the sequential sense: the same instance supports many sequential `with config.override(...):` blocks and supports nested ones in the same thread. Thread isolation (using `threading.local` for the scope stack) is **optional** — there's a single test marked "optional" that checks it.
- Exceptions inside a `with` block must still restore the previous configuration (and still propagate — do not suppress).
- `snapshot()` must return a new dict on each call (mutating the returned dict does not affect the config).
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it via the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the scope stack</summary>

Keep an internal list (or deque) of "override layers," each a dict of `{key: value_or_MISSING}`. The base configuration is layer 0 and is never popped. `config[key]` walks from the top of the stack down and returns the first hit — unless the first hit is `MISSING`, in which case it raises `KeyError` (the key is explicitly deleted in that scope). `override` pushes a layer on `__enter__` and pops it on `__exit__`.

This is a classic scoped-lookup pattern. The same data structure powers lexical scoping in interpreters.

</details>

<details>
<summary>Hint 2 — class-based vs generator-based context manager</summary>

Both work. The class-based form has `config.override` return a small `_OverrideScope` object with `__enter__` / `__exit__` that push/pop on the config's scope stack. The generator-based form has `@contextmanager` around a function that pushes on entry, `yield`s, and pops in a `finally`. Either is fine.

Note that a generator-based context manager is single-use: each call to the decorated function returns a fresh one, which matches the usage pattern here — users always write `with config.override(**kwargs):`, never `cm = config.override(...); with cm: ...; with cm: ...`.

</details>

<details>
<summary>Hint 3 — the decorator form (`overriding`)</summary>

`overriding(**kwargs)` should return something that works as a decorator. The simplest path is to have it return a function that wraps another function:

```
def overriding(self, **kwargs):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            with self.override(**kwargs):
                return fn(*a, **kw)
        return wrapper
    return decorator
```

If you prefer, `@contextmanager` functions and anything inheriting from `contextlib.ContextDecorator` automatically work as decorators — so if `override` returns a `@contextmanager` generator, you can often re-use it for `overriding` with a thin wrapper. The explicit closure version is fine too and is clearer to read.

</details>

<details>
<summary>Hint 4 — the `MISSING` sentinel</summary>

Use a module-level singleton:

```
MISSING = object()
```

In lookup: if a scope has a key mapped to `MISSING`, treat it as "this key is deleted at this scope" — raise `KeyError`, don't keep looking at lower scopes. In iteration and `len` and `snapshot`, the effective set of keys excludes keys deleted by `MISSING`.

Because `MISSING` is a sentinel — identity-compared with `is` — do not let it be `None` or `""` or any other value a caller might legitimately want to use.

</details>

<details>
<summary>Hint 5 — `snapshot()` and effective config</summary>

The effective configuration is "merge all scopes from bottom up, then filter out anything currently `MISSING`." `snapshot()` returns a plain `dict` of that. Because the implementation already needs this effective-view logic for `__iter__` / `__contains__` / `__getitem__` / `__len__`, factor out a helper that builds the effective dict and have all those methods call it.

</details>

<details>
<summary>Hint 6 — exceptions and restoration</summary>

If you use the class form, the scope stack's `pop` happens in `__exit__`, which Python calls on every exit path including exceptions. Return `None` from `__exit__` so exceptions still propagate. If you use the generator form, wrap the `yield` in `try` / `finally` with the `pop` inside the `finally` — same guarantee, same rule (see section 3).

</details>

<details>
<summary>Hint 7 — optional thread isolation</summary>

If you pursue the optional threading test, replace the plain list-of-scopes with a `threading.local()` whose `scopes` attribute is a list. Each thread gets its own stack. Careful: the base configuration is shared across threads, but the override stack is per-thread. An easy trick is to lazily initialize the thread-local stack in every method that reads or writes it (since `threading.local` doesn't auto-create attributes on new threads).

</details>

## Reference

See the module sections for refreshers: the class protocol (section 2), generator-based CMs (section 3), and the temp-config / decorator patterns (section 6).
