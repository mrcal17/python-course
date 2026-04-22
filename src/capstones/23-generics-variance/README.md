# Module 23 Capstone: Typed Collections Library

## Goal

Build a small library of generic data structures using PEP 695 syntax: a `Stack[T]`, an `LRUCache[K, V]`, a `Pipeline[In, Out]` that composes functions fluently, and a protocol-based `longest` helper that works on any iterable of items with a length. By the end, the generic type parameters flow correctly through every operation — push a `Stack[int]` and the static type of `pop()` is `int`; chain a `Pipeline[str, int].then(len).then(lambda n: n > 0)` and the final `.run()` is typed as returning `bool`.

## Why it matters

These four classes cover the common shapes of generics in practice:

- **`Stack[T]`** is the textbook single-parameter generic container.
- **`LRUCache[K, V]`** shows two independent parameters and a hashable-key constraint (an ordinary dict-like API, with eviction).
- **`Pipeline[In, Out]`** demonstrates *type threading* — each `.then(fn)` call changes the output type, so the static type of the pipeline evolves as you compose. This is where generics earn their keep: the signatures describe the transformation.
- **`longest`** and `SupportsLen` exercise structural typing — a `Protocol` that's satisfied by `list`, `str`, `dict`, and any class with a `__len__`, without any of them inheriting from anything.

Use PEP 695 syntax (`class Stack[T]:`, `def longest[T: SupportsLen](xs: Iterable[T]) -> T:`) throughout.

## Required API

Implement the following in `starter.py`. Use PEP 695 inline type parameters.

### `Stack[T]`

- `push(item: T) -> None`
- `pop() -> T` — raises `IndexError` on empty stack.
- `peek() -> T` — raises `IndexError` on empty stack; does not remove.
- `__len__() -> int`

### `LRUCache[K, V]` (where `K` is hashable)

- `__init__(max_size: int)` — `max_size` must be >= 1; raise `ValueError` otherwise.
- `get(key: K) -> V | None` — returns the value if present (and marks it most-recently-used), else `None`.
- `put(key: K, value: V) -> None` — inserts/updates; if that pushes the cache above `max_size`, evict the *least*-recently-used entry. "Used" means a successful `get` or `put`.
- `__len__() -> int`
- `__contains__(key: K) -> bool` — does NOT count as a use (no LRU reorder).

Hint: `collections.OrderedDict` has `.move_to_end` and `.popitem(last=False)` — both are fit-for-purpose here.

### `Pipeline[In, Out]`

A fluent, chainable pipeline of pure functions.

- `Pipeline()` — the empty pipeline, typed `Pipeline[In, In]` (identity — `In` equals `Out`). In tests this is usually created as `Pipeline[int, int]()` or similar at the call site to pin `In`.
- `then[Next](fn: Callable[[Out], Next]) -> Pipeline[In, Next]` — returns a NEW pipeline with `fn` appended. The input type stays `In`; the output type becomes `Next`.
- `run(value: In) -> Out` — applies each stage in order to `value` and returns the final result.
- Chaining example: `Pipeline[str, str]().then(len).then(lambda n: n * 2).run("hello")` returns `10`.

Implementation note: `.then` must return a new `Pipeline` object (not mutate `self`), so that shared starting pipelines are safe.

### `SupportsLen` and `longest`

- `SupportsLen` — a `typing.Protocol` with one method: `__len__(self) -> int`. Decorate with `@runtime_checkable` so `isinstance(x, SupportsLen)` works.
- `longest[T: SupportsLen](xs: Iterable[T]) -> T` — return the element with the greatest length. Raise `ValueError` on an empty iterable. Ties: return the first one seen.

## Rules

- Python 3.12+.
- Standard library only. `typing`, `collections`, and `collections.abc` are fair game; no third-party packages.
- Use PEP 695 syntax (`class Name[T]:`, `def name[T](...)`, `type Alias[T] = ...`) throughout. Do NOT import `TypeVar` or `Generic` from `typing` — the whole point is the new syntax.
- `from __future__ import annotations` at the top of `starter.py` is fine but not required.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — `Stack[T]` backing storage</summary>

A plain `list[T]` attribute does everything `Stack` needs. Append on `push`, `.pop()` on pop, `[-1]` on peek. Don't overthink — the interesting thing is the type parameter, not the data structure.

</details>

<details>
<summary>Hint 2 — `LRUCache` with `OrderedDict`</summary>

`collections.OrderedDict` is designed for exactly this. Key operations:

- `d.move_to_end(key)` — promote a key to most-recently-used position.
- `d.popitem(last=False)` — pop the *oldest* entry (least-recently-used).
- Regular `d[key] = value` inserts at the most-recent end if new.

Your `get` should do `move_to_end` on hit; your `put` should insert, then if `len > max_size`, `popitem(last=False)`.

</details>

<details>
<summary>Hint 3 — `Pipeline` internal storage</summary>

Store the chain as a `list[Callable]`. Every `.then(fn)` creates a new `Pipeline` whose internal list is `self._fns + [fn]` — a fresh list, not a mutation. `run(value)` folds: `result = value; for f in self._fns: result = f(result); return result`. Short, obvious, correct.

For the typing: declare `class Pipeline[In, Out]:`, then inside `then` introduce a fresh parameter: `def then[Next](self, fn: Callable[[Out], Next]) -> "Pipeline[In, Next]":`. The input type `In` is preserved; the output type becomes `Next`.

</details>

<details>
<summary>Hint 4 — `longest` with a bounded generic and a Protocol</summary>

```
@runtime_checkable
class SupportsLen(Protocol):
    def __len__(self) -> int: ...

def longest[T: SupportsLen](xs: Iterable[T]) -> T:
    ...
```

The bound `T: SupportsLen` tells the checker that elements support `len()`. Inside, accumulate the running best via a single pass, comparing `len(current_best)` to `len(candidate)`. Raise `ValueError` if the input is empty.

</details>

## Reference

See the module sections for refreshers on each concept:

- Generic classes — `../../content/modules/23-generics-variance/sections/3-generic-classes.mdx`
- PEP 695 syntax — `../../content/modules/23-generics-variance/sections/2-pep-695-syntax.mdx`
- Protocols — `../../content/modules/23-generics-variance/sections/5-protocols.mdx`
- Self and ParamSpec — `../../content/modules/23-generics-variance/sections/6-paramspec-self.mdx`
