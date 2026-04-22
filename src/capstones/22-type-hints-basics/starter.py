"""
Inventory management module.

Products are represented as dicts with keys:
    - "name":     str    — the product name (unique within the inventory)
    - "category": str    — e.g. "electronics", "food", "clothing"
    - "price":    float  — unit price in dollars
    - "stock":    int    — number of units on hand (>= 0)

Your task: add full type annotations to every function, method, and relevant
module-level constant in this file, using Python 3.12 syntax. The behavior of
the code must not change.

You will need:
    - `TypedDict` for the Item type.
    - `Callable` from `collections.abc` for the filter parameter.
    - `| None` (PEP 604) for optional returns.
    - Generics with the 3.12 `[T]` syntax for `first_matching`.
    - Plain `list`, `dict`, `str`, `int`, `float` everywhere else.

See README.md for the full spec and tests.py for the verification tests.
"""

from typing import TypedDict
from collections.abc import Callable


# ---- TODO: define an Item TypedDict with name/category/price/stock ----
# For now, replace this stub with a real TypedDict.
# Item = ...
#
# (The rest of the file references `Item` in comments; once you define it, you
# can use it as an annotation wherever an item appears.)


# ---- Module-level constants ----
# TODO: annotate these. What type is each?
DEFAULT_LOW_STOCK_THRESHOLD = 5
CURRENCY_SYMBOL = "$"
VALID_CATEGORIES = ["electronics", "food", "clothing", "books", "other"]


# ---- Free functions ----

def format_price(price):
    """Format a price with the currency symbol."""
    return f"{CURRENCY_SYMBOL}{price:.2f}"


def first_matching(items, pred):
    """Return the first item matching the predicate, or None."""
    for item in items:
        if pred(item):
            return item
    return None


def validate_item(item):
    """Check that a dict looks like a valid Item. Returns True or False."""
    required = ("name", "category", "price", "stock")
    if not all(k in item for k in required):
        return False
    if not isinstance(item["name"], str):
        return False
    if not isinstance(item["category"], str):
        return False
    if not isinstance(item["price"], (int, float)):
        return False
    if not isinstance(item["stock"], int):
        return False
    if item["stock"] < 0 or item["price"] < 0:
        return False
    return True


# ---- The Inventory class ----

class Inventory:
    """A simple in-memory inventory of items, keyed by name."""

    def __init__(self):
        # Map from item name to the full item dict.
        self._items = {}

    def add_item(self, item):
        """Add an item. Overwrites any existing item with the same name."""
        if not validate_item(item):
            raise ValueError(f"invalid item: {item}")
        self._items[item["name"]] = item

    def remove_item(self, name):
        """Remove the item with the given name. Returns the removed item or None."""
        return self._items.pop(name, None)

    def get(self, name):
        """Return the item with the given name, or None if not found."""
        return self._items.get(name)

    def find_by_category(self, category, filter_fn=None):
        """
        Return a list of items in the given category.

        If `filter_fn` is provided, further restrict to items for which
        `filter_fn(item)` is True.
        """
        matches = [it for it in self._items.values() if it["category"] == category]
        if filter_fn is not None:
            matches = [it for it in matches if filter_fn(it)]
        return matches

    def total_value(self):
        """Return the sum of price * stock across all items."""
        return sum(it["price"] * it["stock"] for it in self._items.values())

    def low_stock(self, threshold=DEFAULT_LOW_STOCK_THRESHOLD):
        """Return items whose stock is at or below the threshold."""
        return [it for it in self._items.values() if it["stock"] <= threshold]

    def __len__(self):
        return len(self._items)

    def __contains__(self, name):
        return name in self._items
