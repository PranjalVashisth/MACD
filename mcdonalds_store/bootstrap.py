from __future__ import annotations

from mcdonalds_store.catalog import MenuCatalog
from mcdonalds_store.repositories import (
    CounterTaskRepository,
    OrderRepository,
    PreparationCounterRepository,
)
from mcdonalds_store.services import OrderRouter, PickupBoard, StoreManagementSystem


def build_store(catalog: MenuCatalog | None = None) -> StoreManagementSystem:
    return StoreManagementSystem(
        catalog=catalog or MenuCatalog.default(),
        order_repository=OrderRepository(),
        task_repository=CounterTaskRepository(),
        counter_repository=PreparationCounterRepository(),
        router=OrderRouter(),
        pickup_board=PickupBoard(),
    )
