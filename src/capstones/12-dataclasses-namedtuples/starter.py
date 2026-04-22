from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple


class Ingredient(NamedTuple):
    name: str
    cost: float


@dataclass(frozen=True)
class Pizza:
    size: str
    toppings: tuple[Ingredient, ...]

    def __post_init__(self) -> None:
        raise NotImplementedError

    @classmethod
    def base_price(cls, size: str) -> float:
        raise NotImplementedError

    @property
    def total_price(self) -> float:
        raise NotImplementedError


@dataclass
class Order:
    id: int
    customer: str
    pizzas: list[Pizza] = field(default_factory=list)

    def add_pizza(self, pizza: Pizza) -> None:
        raise NotImplementedError

    def remove_pizza(self, pizza: Pizza) -> None:
        raise NotImplementedError


@dataclass(frozen=True, slots=True)
class Receipt:
    order_id: int
    customer: str
    pizzas: tuple[Pizza, ...]
    total: float

    @classmethod
    def from_order(cls, order: Order) -> "Receipt":
        raise NotImplementedError
