# Module 29 Capstone: `Wrapped`

## Goal

Build a JSON-to-object wrapper. `Wrapped(data)` takes a JSON-like nested structure — a dict, a list of dicts, or any combination — and exposes it as an object graph where you can walk the tree with attribute access instead of subscripting: `w.user.address.city` instead of `w["user"]["address"]["city"]`. Leaf values (strings, numbers, booleans, `None`) come through untouched; nested dicts become `Wrapped` objects; lists of dicts become lists of `Wrapped` objects that you can still index and iterate normally.

## Why it matters

This exact class gets written, in some form, in almost every Python codebase that talks to a JSON API. Config libraries, test fixtures built from YAML, feature flag clients, cloud SDKs — they all expose nested structured data as attribute-accessible objects, and they all end up looking like this. It's the canonical use of `__getattr__`. Writing one by hand, including the edge cases (`dir()` support, reserved-word keys, `hasattr` compatibility), is the exercise that welds the whole module together.

## Required behavior

Implement `Wrapped` in `starter.py`. It must satisfy:

- `Wrapped(data)` where `data` is a dict, a list, or any nested combination of those containing JSON-compatible leaves.
- **Attribute access**: `Wrapped({"a": 1}).a == 1`. Leaf values are returned directly.
- **Nested attribute access**: `Wrapped({"a": {"b": 1}}).a.b == 1`. Nested dicts are wrapped lazily as accessed.
- **Lists**: `Wrapped([{"x": 1}, {"x": 2}])` is indexable — `w[0].x == 1`, `w[1].x == 2` — and iterable, with each element wrapped on the fly.
- **Missing attributes**: `w.nope` raises `AttributeError` (never `KeyError`), so that `hasattr(w, "nope")` returns `False`.
- **`__dir__`**: when the underlying data is a dict, `dir(w)` includes every top-level key. (For list-backed instances, return an empty list or the default — pick one.)
- **`__repr__`**: looks like `Wrapped({'a': 1})` or `Wrapped([{'a': 1}, {'b': 2}])` — the underlying data's repr, prefixed with `Wrapped(` and suffixed with `)`.
- **Subscript fallback**: `w["class"]` works for keys that collide with Python keywords or with methods/attributes of `Wrapped` itself. This is the escape hatch for names you can't reach via attribute syntax.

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
<summary>Hint 1 — where to put the raw data</summary>

Store the raw dict/list on the instance under a name you can reach without going through `__getattr__`. A conventional choice is `_data`. Because your own `__getattr__` will probably reference `self._data`, the bootstrap in `__init__` matters: write it via `object.__setattr__(self, "_data", data)` to avoid any risk of the custom hook firing before `_data` exists.

</details>

<details>
<summary>Hint 2 — where the wrapping happens</summary>

Do the wrapping **at access time**, not at construction time. `__init__` just stores the raw value. `__getattr__` looks up a key in `self._data`, and if the value is a dict or list, returns a `Wrapped` around it; otherwise returns it directly. Same story for `__getitem__` — wrap the result on the way out. This is what "lazy" means here: you never walk the whole tree unless someone asks for all of it.

</details>

<details>
<summary>Hint 3 — the AttributeError vs. KeyError thing</summary>

Your `__getattr__` will do something like `return self._data[name]` inside a try block. The dict lookup raises `KeyError` on miss. You must catch that and re-raise as `AttributeError(name)` — otherwise `hasattr` breaks. The idiomatic shape is `try: ... except KeyError: raise AttributeError(name) from None`.

</details>

<details>
<summary>Hint 4 — handling list data</summary>

`Wrapped([...])` should behave like a list of wrapped items. Two reasonable designs: (a) make `Wrapped` handle both dicts and lists, branching on `isinstance(self._data, list)` in `__getitem__`, `__iter__`, and `__len__`; or (b) at access time, if you find a list value, return a plain Python `list` of `Wrapped` items rather than wrapping the list itself. The tests assume (a) — the result of `Wrapped([...])` is itself a `Wrapped` that behaves like a list. Design accordingly.

</details>

<details>
<summary>Hint 5 — iteration</summary>

If `self._data` is a list, `__iter__` should yield `Wrapped(x) if isinstance(x, (dict, list)) else x` for each element. If it's a dict, there's no one obviously right iteration behavior — the tests only check iteration for the list case, so you can either raise `TypeError` for dict-backed instances, or iterate the dict's values (matching dict iteration). Pick one, write one line, move on.

</details>

<details>
<summary>Hint 6 — the subscript fallback</summary>

`__getitem__` needs to work two ways: (a) integer index into a list-backed `Wrapped`; (b) string key fallback for a dict-backed `Wrapped`, to rescue keys that collide with Python keywords (`class`, `for`, `def`) or with methods of `Wrapped` itself. One method body, a type check on the argument, two branches.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
