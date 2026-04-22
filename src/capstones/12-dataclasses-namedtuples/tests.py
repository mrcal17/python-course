from __future__ import annotations

from dataclasses import FrozenInstanceError

from starter import Ingredient, Order, Pizza, Receipt


# ---------- Ingredient (NamedTuple) ----------

def test_ingredient_named_access():
    ing = Ingredient("mozzarella", 1.5)
    assert ing.name == "mozzarella"
    assert ing.cost == 1.5


def test_ingredient_positional_access():
    ing = Ingredient("basil", 0.5)
    assert ing[0] == "basil"
    assert ing[1] == 0.5


def test_ingredient_unpacks():
    name, cost = Ingredient("pepperoni", 2.0)
    assert name == "pepperoni"
    assert cost == 2.0


def test_ingredient_is_tuple():
    assert isinstance(Ingredient("x", 1.0), tuple)


def test_ingredient_sorts_by_name_then_cost():
    ings = [
        Ingredient("tomato", 0.5),
        Ingredient("basil", 0.5),
        Ingredient("basil", 0.25),
    ]
    assert sorted(ings) == [
        Ingredient("basil", 0.25),
        Ingredient("basil", 0.5),
        Ingredient("tomato", 0.5),
    ]


def test_ingredient_is_hashable():
    ing = Ingredient("olive", 0.75)
    assert hash(ing) == hash(("olive", 0.75))


def test_ingredient_equality():
    assert Ingredient("cheese", 1.0) == Ingredient("cheese", 1.0)
    assert Ingredient("cheese", 1.0) != Ingredient("cheese", 2.0)


# ---------- Pizza (frozen dataclass) ----------

def test_pizza_construction_ok():
    p = Pizza("M", (Ingredient("cheese", 1.0),))
    assert p.size == "M"
    assert p.toppings == (Ingredient("cheese", 1.0),)


def test_pizza_rejects_bad_size():
    try:
        Pizza("XL", (Ingredient("cheese", 1.0),))
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_pizza_rejects_empty_toppings():
    try:
        Pizza("M", ())
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_pizza_accepts_all_valid_sizes():
    for size in ("S", "M", "L"):
        p = Pizza(size, (Ingredient("cheese", 1.0),))
        assert p.size == size


def test_pizza_is_frozen():
    p = Pizza("M", (Ingredient("cheese", 1.0),))
    try:
        p.size = "L"
        raised = False
    except FrozenInstanceError:
        raised = True
    assert raised


def test_pizza_equality():
    a = Pizza("M", (Ingredient("cheese", 1.0),))
    b = Pizza("M", (Ingredient("cheese", 1.0),))
    assert a == b


def test_pizza_is_hashable():
    p = Pizza("M", (Ingredient("cheese", 1.0),))
    assert hash(p) == hash(Pizza("M", (Ingredient("cheese", 1.0),)))


def test_pizza_usable_as_dict_key():
    p = Pizza("L", (Ingredient("pepperoni", 2.0),))
    d = {p: "favorite"}
    assert d[Pizza("L", (Ingredient("pepperoni", 2.0),))] == "favorite"


def test_pizza_set_deduplicates():
    a = Pizza("M", (Ingredient("cheese", 1.0),))
    b = Pizza("M", (Ingredient("cheese", 1.0),))
    c = Pizza("L", (Ingredient("cheese", 1.0),))
    assert len({a, b, c}) == 2


def test_pizza_base_price():
    assert Pizza.base_price("S") == 8.0
    assert Pizza.base_price("M") == 10.0
    assert Pizza.base_price("L") == 12.0


def test_pizza_total_price_no_toppings_cost():
    p = Pizza("M", (Ingredient("cheese", 0.0),))
    assert p.total_price == 10.0


def test_pizza_total_price_with_toppings():
    p = Pizza("L", (Ingredient("pepperoni", 2.0), Ingredient("olive", 0.5)))
    assert p.total_price == 12.0 + 2.0 + 0.5


# ---------- Order (mutable dataclass) ----------

def test_order_construction():
    o = Order(id=1, customer="Ada")
    assert o.id == 1
    assert o.customer == "Ada"
    assert o.pizzas == []


def test_order_pizzas_default_is_independent_per_instance():
    a = Order(id=1, customer="Ada")
    b = Order(id=2, customer="Bob")
    a.pizzas.append(Pizza("S", (Ingredient("cheese", 1.0),)))
    assert b.pizzas == []


def test_order_is_mutable():
    o = Order(id=1, customer="Ada")
    o.customer = "Ada Lovelace"
    assert o.customer == "Ada Lovelace"


def test_order_add_pizza():
    o = Order(id=1, customer="Ada")
    p = Pizza("M", (Ingredient("cheese", 1.0),))
    o.add_pizza(p)
    assert o.pizzas == [p]


def test_order_remove_pizza():
    o = Order(id=1, customer="Ada")
    p1 = Pizza("M", (Ingredient("cheese", 1.0),))
    p2 = Pizza("L", (Ingredient("pepperoni", 2.0),))
    o.add_pizza(p1)
    o.add_pizza(p2)
    o.remove_pizza(p1)
    assert o.pizzas == [p2]


def test_order_is_unhashable():
    o = Order(id=1, customer="Ada")
    try:
        hash(o)
        raised = False
    except TypeError:
        raised = True
    assert raised


# ---------- Receipt (frozen slotted dataclass) ----------

def test_receipt_from_order_captures_fields():
    o = Order(id=42, customer="Ada")
    p = Pizza("M", (Ingredient("cheese", 1.0),))
    o.add_pizza(p)
    r = Receipt.from_order(o)
    assert r.order_id == 42
    assert r.customer == "Ada"
    assert r.pizzas == (p,)


def test_receipt_total_sums_pizza_totals():
    o = Order(id=1, customer="Ada")
    o.add_pizza(Pizza("S", (Ingredient("cheese", 1.0),)))   # 8 + 1 = 9
    o.add_pizza(Pizza("L", (Ingredient("pepperoni", 2.0),)))  # 12 + 2 = 14
    r = Receipt.from_order(o)
    assert r.total == 23.0


def test_receipt_is_snapshot_not_live_view():
    o = Order(id=1, customer="Ada")
    o.add_pizza(Pizza("M", (Ingredient("cheese", 1.0),)))
    r = Receipt.from_order(o)
    o.add_pizza(Pizza("L", (Ingredient("pepperoni", 2.0),)))
    # Mutating the order after building the receipt must NOT affect the receipt.
    assert len(r.pizzas) == 1


def test_receipt_is_frozen():
    o = Order(id=1, customer="Ada")
    o.add_pizza(Pizza("M", (Ingredient("cheese", 1.0),)))
    r = Receipt.from_order(o)
    try:
        r.customer = "Bob"
        raised = False
    except FrozenInstanceError:
        raised = True
    assert raised


def test_receipt_is_hashable():
    o = Order(id=1, customer="Ada")
    o.add_pizza(Pizza("M", (Ingredient("cheese", 1.0),)))
    r = Receipt.from_order(o)
    assert hash(r) == hash(Receipt.from_order(o))


def test_receipt_has_slots_no_dict():
    o = Order(id=1, customer="Ada")
    o.add_pizza(Pizza("M", (Ingredient("cheese", 1.0),)))
    r = Receipt.from_order(o)
    # slots=True removes the per-instance __dict__.
    assert not hasattr(r, "__dict__")
