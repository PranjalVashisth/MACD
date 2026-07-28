from __future__ import annotations

from mcdonalds_store.models import CounterType, MenuItem
from mcdonalds_store.exceptions import UnknownMenuItemError


class MenuCatalog:
    def __init__(self, items: list[MenuItem]) -> None:
        self._items = {item.name.lower(): item for item in items}

    @classmethod
    def default(cls) -> "MenuCatalog":
        return cls(
            [
                MenuItem("big_mac", "Big Mac", CounterType.BURGER),
                MenuItem("mcchicken", "McChicken", CounterType.BURGER),
                MenuItem("cheeseburger", "Cheeseburger", CounterType.BURGER),
                MenuItem("coke", "Coke", CounterType.BEVERAGE_DESSERT),
                MenuItem("ice_cream", "Ice Cream", CounterType.BEVERAGE_DESSERT),
                MenuItem("mcflurry", "McFlurry", CounterType.BEVERAGE_DESSERT),
                MenuItem("fries", "Fries", CounterType.FRIES),
            ]
        )

    def get(self, item_name: str) -> MenuItem:
        item = self._items.get(item_name.lower())
        if item is None:
            raise UnknownMenuItemError(f"Unknown menu item: {item_name}")
        return item

    def list_items(self) -> list[MenuItem]:
        return list(self._items.values())
