# Module 12 Capstone: Pizza Ordering System

## Goal

Model a small domain — pizzas, orders, and receipts — using the right record type in each place. By the end of this exercise you will have four classes, each picked deliberately: one `NamedTuple` for a tuple-like value, one `@dataclass(frozen=True)` for a validated immutable entity, one plain `@dataclass` for a mutable aggregate, and one `@dataclass(frozen=True, slots=True)` for a receipt snapshot. The exercise is less about pizza than about feeling the shape of the decisions.

## Why it matters

Record types look interchangeable until you're three months into a codebase and the wrong pick is causing friction. A `NamedTuple` invoice line you want to edit becomes a parade of `_replace` calls. A mutable `@dataclass` coordinate you want in a set crashes on insertion. A hand-written frozen class accumulates fifty lines of boilerplate. Practicing the mapping — "this is a value / this is a mutable entity / this is a tuple-like pair / this is a snapshot" onto the right stdlib tool is how you stop paying that tax later.

## Required classes

Implement each of the following in `starter.py`:

### `Ingredient(NamedTuple)`

A tuple-like value with two fields:

- `name: str` — e.g. `"mozzarella"`.
- `cost: float` — the per-unit cost added to the pizza.

Requirements:

- Tuple behavior: indexing (`ing[0]`), unpacking (`name, cost = ing`), and sorting with `sorted(ingredients)` (which should sort by name alphabetically, then by cost).
- Immutable and hashable.

### `Pizza` — `@dataclass(frozen=True)`

An immutable, validated pizza:

- `size: str` — must be one of `"S"`, `"M"`, `"L"`. Anything else raises `ValueError` from `__post_init__`.
- `toppings: tuple[Ingredient, ...]` — at least one topping. Empty tuple raises `ValueError`.
- A `base_price(cls, size: str) -> float` **classmethod** returning 8.0 for `"S"`, 10.0 for `"M"`, 12.0 for `"L"`.
- A `total_price` **property** returning `base_price(size) + sum of topping costs`.

Requirements:

- Frozen (attempting `pizza.size = "XL"` raises `FrozenInstanceError`).
- Hashable: `Pizza("M", (Ingredient("cheese", 1.0),))` is usable as a dict key and in sets.

### `Order` — `@dataclass` (mutable)

A mutable aggregate:

- `id: int`.
- `customer: str`.
- `pizzas: list[Pizza]` — defaults to an empty list via `field(default_factory=list)`.
- `add_pizza(pizza: Pizza) -> None` — appends to `self.pizzas`.
- `remove_pizza(pizza: Pizza) -> None` — removes the first matching pizza; raises `ValueError` if not found (the list's default behavior).

Requirements:

- Mutable: `order.customer = "..."` works; adding/removing pizzas works.
- Not required to be hashable (default `@dataclass` is unhashable, which is correct for a mutable aggregate).

### `Receipt` — `@dataclass(frozen=True, slots=True)`

An immutable snapshot:

- `order_id: int`.
- `customer: str`.
- `pizzas: tuple[Pizza, ...]` — stored as a tuple (so the snapshot can't reflect later mutation of the order's list).
- `total: float`.
- A classmethod `from_order(cls, order: Order) -> Receipt` that builds a receipt from an `Order`, computing `total` by summing every pizza's `total_price`.

Requirements:

- Frozen and hashable.
- `slots=True` (no per-instance `__dict__`).
- Snapshot semantics: mutating the `Order` after constructing the `Receipt` must NOT affect the receipt.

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
<summary>Hint 1 — why a NamedTuple for Ingredient?</summary>

`Ingredient` is small, valueless of identity beyond its fields, and benefits directly from tuple-ness: `sorted(ingredients)` works lex-first by name, then by cost, without a `key=` function. You also get unpacking (`name, cost = ing`) for free. None of those features are needed on `Pizza` or `Order`, which is why those use dataclasses.

</details>

<details>
<summary>Hint 2 — how does __post_init__ raise on a frozen dataclass?</summary>

`__post_init__` runs *after* field assignment but *before* the constructor returns. You can read `self.size` and `self.toppings` freely. Just `raise ValueError(...)` if the fields are invalid — no need to unfreeze or `object.__setattr__`. The frozen-ness only blocks reassignment of *existing* attributes, not validation.

</details>

<details>
<summary>Hint 3 — toppings as a tuple, not a list</summary>

A frozen dataclass is only truly immutable if its fields are immutable. A `list` of ingredients would let callers mutate `pizza.toppings` in place, defeating `frozen=True`. Using a `tuple[Ingredient, ...]` means the topping collection itself can't change. Same idea for `Receipt.pizzas`: the field type is `tuple[Pizza, ...]`, not `list[Pizza]`, specifically so that the snapshot can't be altered after construction.

</details>

<details>
<summary>Hint 4 — Receipt.from_order</summary>

`from_order` is a classic factory classmethod. Signature: `@classmethod\ndef from_order(cls, order: Order) -> "Receipt": ...`. It reads `order.id`, `order.customer`, and `order.pizzas`, then constructs a `Receipt(order_id=..., customer=..., pizzas=tuple(order.pizzas), total=sum(p.total_price for p in order.pizzas))`. The `tuple(order.pizzas)` is the snapshot — it captures the *current* pizzas into a new tuple, independent of the order's list.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/12-dataclasses-namedtuples/`
