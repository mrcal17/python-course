# Module 22 Capstone: Annotate `Inventory`

## Goal

You're given a working but un-annotated module — `starter.py`, an `Inventory` class that tracks products, filters them, and computes summary statistics. Your job is to add **full, correct type annotations** to every function, method, and relevant module-level constant, using modern Python 3.12 syntax. The behavior must not change: all existing functional tests continue to pass. What does change is that your annotations become checkable documentation, and the provided tests verify that your annotations match what the code actually does.

## Why it matters

This is what adding types to a real codebase looks like. In the wild you almost never get to design a typed system from scratch; instead you get 80 lines of plain Python that *works* and you retrofit annotations onto it, one function at a time. Doing this well requires reading the code closely enough to know what each parameter truly accepts and what each function returns — which is itself a valuable exercise, because it surfaces ambiguity you'd otherwise miss (what if the list is empty? what if the callable returns something weird?). By the end, the module is self-documenting, `mypy --strict` is silent, and the next reader can understand every interface without running the code.

## What to annotate

Every function and method signature in `starter.py` needs full annotations:

- All parameters (including `self`-bearing method parameters other than `self` itself).
- All return types — use `-> None` for functions with no meaningful return.
- Module-level constants where the inferred type is misleading or useful to state explicitly.
- `Item` is a `TypedDict`. Keep it as `TypedDict` and make sure its field types are correct.
- The `filter_fn` parameter of `find_by_category` takes a callable — use `Callable` from `collections.abc`.
- For any function whose return value can legitimately be "none found," use `| None` (PEP 604), not `Optional[...]`.
- Use generics (3.12 `[T]` syntax) if a function's input type should flow to its output type. The filter utility `first_matching` is the classic case.

## Rules

- Python 3.12+.
- Standard library only.
- Modern syntax everywhere: `list[int]` not `List[int]`, `int | None` not `Optional[int]`, `def first[T](...)` not `TypeVar`.
- Do not import from `typing` unless you need something specific (`TypedDict`, `NotRequired`, `Literal`, `Any`, `get_type_hints`, `TYPE_CHECKING`). You should *not* need `List`, `Dict`, `Tuple`, `Optional`, `Union`, or `TypeVar`.
- Callables come from `collections.abc`, not `typing`.
- Do not change the *behavior* of any function. You are adding annotations, not rewriting logic.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Optionally, to verify your annotations with a real checker (highly recommended — this is the whole point):

```
pip install mypy
mypy --strict starter.py
```

`mypy --strict` should report zero errors on a correct solution.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — what type is an Item?</summary>

The starter comments and code make it clear `Item` is a dict with specific keys: `name`, `category`, `price`, `stock`. Define it as a `TypedDict`:

```python
class Item(TypedDict):
    name: str
    category: str
    price: float
    stock: int
```

Now wherever you see an item being handled, its type is `Item` — and `item["price"]` is statically known to be a `float`.

</details>

<details>
<summary>Hint 2 — the `filter_fn` parameter</summary>

`find_by_category` optionally takes a callable that further filters the matching items. The callable takes one `Item` and returns a `bool`. The type is `Callable[[Item], bool]` — and since it's optional (`None` means "no additional filter"), the full annotation is `Callable[[Item], bool] | None`.

```python
from collections.abc import Callable

def find_by_category(self, category: str, filter_fn: Callable[[Item], bool] | None = None) -> list[Item]:
    ...
```

</details>

<details>
<summary>Hint 3 — generics on `first_matching`</summary>

`first_matching` is a standalone helper that returns the first element of a list matching a predicate, or `None`. It's generic: the element type is whatever the caller's list contains. Use 3.12 `[T]` syntax:

```python
def first_matching[T](items: list[T], pred: Callable[[T], bool]) -> T | None:
    for item in items:
        if pred(item):
            return item
    return None
```

No `TypeVar` import, no separate declaration — the `[T]` declares the type parameter inline.

</details>

<details>
<summary>Hint 4 — optional returns</summary>

`remove_item` returns either the removed `Item` or `None` if no such item was found. That's `Item | None`. The PEP 604 pipe syntax does not require any import. Do **not** write `Optional[Item]` — it works, but the checker accepts both and the modern style is the pipe.

</details>

<details>
<summary>Hint 5 — verifying your annotations</summary>

The tests in `tests.py` use `typing.get_type_hints(func)` to read annotations back and compare them to expected values. For example:

```python
def test_add_item_takes_an_Item():
    hints = get_type_hints(Inventory.add_item)
    assert hints["item"] is Item
```

This is a good habit: annotations are metadata, and you can read them back to confirm they're what you think they are. If a test fails with `KeyError: 'item'` or `AssertionError: Item is not ...`, your annotation for that parameter is missing or wrong.

</details>

## Reference

See the module sections for concept refreshers:

- Section 2 for basic types and `list[int]`.
- Section 3 for `int | None` and narrowing.
- Section 4 for `Callable` and `Any`.
- Section 5 for `def foo[T](...)` generics.
- Section 6 for `TypedDict`.
- Section 7 for running `mypy`.
