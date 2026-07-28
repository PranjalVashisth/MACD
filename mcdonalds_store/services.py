from __future__ import annotations

from collections import defaultdict

from mcdonalds_store.catalog import MenuCatalog
from mcdonalds_store.exceptions import InvalidOrderError
from mcdonalds_store.models import CounterTask, CounterType, Order, OrderLine, OrderStatus
from mcdonalds_store.repositories import (
    CounterTaskRepository,
    OrderRepository,
    PreparationCounterRepository,
)


class OrderRouter:
    def route(self, order: Order) -> list[CounterTask]:
        grouped_lines: dict[CounterType, list[OrderLine]] = defaultdict(list)
        for line in order.lines:
            grouped_lines[line.menu_item.counter_type].append(line)

        return [
            CounterTask(order_id=order.id, counter_type=counter_type, lines=lines)
            for counter_type, lines in grouped_lines.items()
        ]


class PickupBoard:
    def __init__(self) -> None:
        self._ready_order_ids: list[str] = []

    def mark_ready(self, order_id: str) -> None:
        if order_id not in self._ready_order_ids:
            self._ready_order_ids.append(order_id)

    def ready_orders(self) -> list[str]:
        return list(self._ready_order_ids)


class StoreManagementSystem:
    def __init__(
        self,
        catalog: MenuCatalog,
        order_repository: OrderRepository,
        task_repository: CounterTaskRepository,
        counter_repository: PreparationCounterRepository,
        router: OrderRouter,
        pickup_board: PickupBoard,
    ) -> None:
        self._catalog = catalog
        self._orders = order_repository
        self._tasks = task_repository
        self._counters = counter_repository
        self._router = router
        self._pickup_board = pickup_board

    @classmethod
    def default(cls) -> "StoreManagementSystem":
        return cls(
            catalog=MenuCatalog.default(),
            order_repository=OrderRepository(),
            task_repository=CounterTaskRepository(),
            counter_repository=PreparationCounterRepository(),
            router=OrderRouter(),
            pickup_board=PickupBoard(),
        )

    def place_order(self, requested_items: dict[str, int]) -> Order:
        if not requested_items:
            raise InvalidOrderError("Order must contain at least one item")

        lines: list[OrderLine] = []
        for item_name, quantity in requested_items.items():
            if quantity <= 0:
                raise InvalidOrderError(f"Quantity must be positive for item: {item_name}")
            item = self._catalog.get(item_name)
            lines.append(
                OrderLine(
                    menu_item=item,
                    quantity=quantity,
                )
            )

        order = Order(lines=lines)
        tasks = self._router.route(order)
        order.assign_tasks(tasks)

        self._orders.save(order)
        for task in tasks:
            self._tasks.save(task)
            self._counters.dispatch(task)
        return order

    def start_counter_task(self, task_id: str) -> CounterTask:
        task = self._tasks.get(task_id)
        task.start()
        return task

    def complete_counter_task(self, task_id: str) -> Order:
        task = self._tasks.get(task_id)
        task.complete()

        order = self._orders.get(task.order_id)
        order.refresh_status()
        if order.status == OrderStatus.READY:
            self._pickup_board.mark_ready(order.id)
        return order

    def counter_tasks(self, counter_type: CounterType) -> list[CounterTask]:
        return self._counters.get(counter_type).tasks()

    def ready_orders(self) -> list[str]:
        return self._pickup_board.ready_orders()

    def get_order(self, order_id: str) -> Order:
        return self._orders.get(order_id)
