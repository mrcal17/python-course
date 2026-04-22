from __future__ import annotations

from typing import get_type_hints
from collections.abc import Callable

from starter import (
    Inventory,
    Item,
    first_matching,
    format_price,
    validate_item,
    DEFAULT_LOW_STOCK_THRESHOLD,
    CURRENCY_SYMBOL,
    VALID_CATEGORIES,
)


# ============================================================
# Helper: a couple of sample items to reuse
# ============================================================

def _phone():
    return {"name": "phone", "category": "electronics", "price": 499.99, "stock": 10}


def _bread():
    return {"name": "bread", "category": "food", "price": 3.50, "stock": 2}


def _shirt():
    return {"name": "shirt", "category": "clothing", "price": 25.00, "stock": 0}


# ============================================================
# Behavioral tests — the module must still work as designed.
# ============================================================

def test_add_and_get_item():
    inv = Inventory()
    inv.add_item(_phone())
    assert inv.get("phone") == _phone()


def test_get_missing_returns_none():
    inv = Inventory()
    assert inv.get("nonexistent") is None


def test_add_invalid_item_raises():
    inv = Inventory()
    try:
        inv.add_item({"name": "broken"})  # missing required keys
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_remove_existing_returns_the_item():
    inv = Inventory()
    inv.add_item(_phone())
    removed = inv.remove_item("phone")
    assert removed == _phone()


def test_remove_missing_returns_none():
    inv = Inventory()
    assert inv.remove_item("nope") is None


def test_find_by_category_returns_list():
    inv = Inventory()
    inv.add_item(_phone())
    inv.add_item(_bread())
    assert inv.find_by_category("electronics") == [_phone()]


def test_find_by_category_empty_when_no_match():
    inv = Inventory()
    inv.add_item(_bread())
    assert inv.find_by_category("electronics") == []


def test_find_by_category_with_filter_fn():
    inv = Inventory()
    inv.add_item(_phone())
    inv.add_item({"name": "cable", "category": "electronics", "price": 9.99, "stock": 50})
    result = inv.find_by_category("electronics", filter_fn=lambda it: it["price"] > 100)
    assert len(result) == 1
    assert result[0]["name"] == "phone"


def test_total_value_sums_price_times_stock():
    inv = Inventory()
    inv.add_item({"name": "a", "category": "other", "price": 10.0, "stock": 3})
    inv.add_item({"name": "b", "category": "other", "price": 2.5, "stock": 4})
    assert inv.total_value() == 10.0 * 3 + 2.5 * 4


def test_low_stock_uses_default_threshold():
    inv = Inventory()
    inv.add_item(_phone())   # stock 10, above default threshold 5
    inv.add_item(_bread())   # stock 2, below
    inv.add_item(_shirt())   # stock 0, below
    result = inv.low_stock()
    names = sorted(it["name"] for it in result)
    assert names == ["bread", "shirt"]


def test_low_stock_with_explicit_threshold():
    inv = Inventory()
    inv.add_item(_phone())
    inv.add_item(_bread())
    result = inv.low_stock(threshold=100)
    assert len(result) == 2


def test_len_reflects_item_count():
    inv = Inventory()
    assert len(inv) == 0
    inv.add_item(_phone())
    inv.add_item(_bread())
    assert len(inv) == 2


def test_contains_checks_by_name():
    inv = Inventory()
    inv.add_item(_phone())
    assert "phone" in inv
    assert "bread" not in inv


def test_format_price_includes_currency():
    assert format_price(3.5) == "$3.50"


def test_first_matching_returns_element_when_found():
    assert first_matching([1, 2, 3, 4], lambda x: x > 2) == 3


def test_first_matching_returns_none_when_not_found():
    assert first_matching([1, 2, 3], lambda x: x > 99) is None


def test_first_matching_works_with_strings():
    assert first_matching(["a", "bb", "ccc"], lambda s: len(s) == 2) == "bb"


def test_validate_item_accepts_good_shape():
    assert validate_item(_phone()) is True


def test_validate_item_rejects_missing_key():
    assert validate_item({"name": "x", "category": "y", "price": 1.0}) is False


def test_validate_item_rejects_negative_stock():
    bad = {"name": "x", "category": "y", "price": 1.0, "stock": -1}
    assert validate_item(bad) is False


# ============================================================
# Annotation-inspection tests — your hints must match reality.
# ============================================================

def test_item_is_a_typeddict():
    # TypedDicts have a __total__ attribute and an __annotations__ dict.
    assert hasattr(Item, "__annotations__")
    assert "name" in Item.__annotations__
    assert "category" in Item.__annotations__
    assert "price" in Item.__annotations__
    assert "stock" in Item.__annotations__


def test_item_field_types_are_correct():
    ann = Item.__annotations__
    assert ann["name"] is str
    assert ann["category"] is str
    assert ann["price"] is float
    assert ann["stock"] is int


def test_add_item_annotations():
    hints = get_type_hints(Inventory.add_item)
    assert hints["item"] is Item
    assert hints["return"] is type(None)


def test_remove_item_annotations():
    hints = get_type_hints(Inventory.remove_item)
    assert hints["name"] is str
    # Return is "Item | None" — which is equivalent to typing.Optional[Item].
    # At the get_type_hints level this becomes the union of Item and NoneType.
    ret = hints["return"]
    # The union form: check by checking both members are representable.
    # A flexible check: repr or str should contain both "Item" and "None".
    r = str(ret)
    assert "Item" in r and "None" in r


def test_get_annotations():
    hints = get_type_hints(Inventory.get)
    assert hints["name"] is str
    r = str(hints["return"])
    assert "Item" in r and "None" in r


def test_find_by_category_parameter_types():
    hints = get_type_hints(Inventory.find_by_category)
    assert hints["category"] is str
    # filter_fn should mention Callable and Item and None.
    filt = str(hints["filter_fn"])
    assert "Callable" in filt or "callable" in filt.lower()
    assert "Item" in filt
    assert "None" in filt


def test_find_by_category_return_is_list_of_item():
    hints = get_type_hints(Inventory.find_by_category)
    # list[Item] — the origin should be list and the arg should be Item.
    ret = hints["return"]
    assert getattr(ret, "__origin__", None) is list
    assert ret.__args__ == (Item,)


def test_total_value_return_type():
    hints = get_type_hints(Inventory.total_value)
    assert hints["return"] is float


def test_low_stock_parameter_and_return():
    hints = get_type_hints(Inventory.low_stock)
    assert hints["threshold"] is int
    ret = hints["return"]
    assert getattr(ret, "__origin__", None) is list
    assert ret.__args__ == (Item,)


def test_format_price_annotations():
    hints = get_type_hints(format_price)
    assert hints["price"] is float
    assert hints["return"] is str


def test_validate_item_annotations():
    hints = get_type_hints(validate_item)
    # We allow either `Item` or a plain `dict` / dict[str, object] — but the
    # natural choice is `dict[str, object]` or similar, because validate_item
    # is checking an unknown dict. Accept a few reasonable shapes.
    item_hint = hints["item"]
    # Reasonable options: Item, dict, dict[str, object], or similar.
    # Just assert the return is bool and the parameter is annotated.
    assert "item" in hints
    assert hints["return"] is bool


def test_first_matching_is_generic():
    # After annotation with `def first_matching[T](items: list[T], pred: Callable[[T], bool]) -> T | None`,
    # get_type_hints returns the generic form. The return type should be a union of T and None;
    # the items arg should be list[T]; the pred arg should be a Callable taking T.
    hints = get_type_hints(first_matching)
    # Just confirm both parameters and return are annotated — the exact
    # TypeVar object varies with the syntax used.
    assert "items" in hints
    assert "pred" in hints
    assert "return" in hints
    # Return must be a union involving None. Depending on how get_type_hints
    # normalizes `T | None`, the repr may be "T | None", "typing.Optional[T]",
    # or similar. All three contain either "None" or "Optional".
    ret_str = str(hints["return"])
    assert ("None" in ret_str) or ("Optional" in ret_str)


def test_inventory_init_has_no_non_self_params_annotated():
    # __init__ takes only self, so there should be no extra parameter hints.
    hints = get_type_hints(Inventory.__init__)
    # Only 'return' (if annotated) should be present; no 'self' in get_type_hints.
    # The return should be None.
    assert hints.get("return", type(None)) is type(None)
