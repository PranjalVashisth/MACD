from __future__ import annotations

from mcdonalds_store.models import CounterTask, CounterType, Order, PreparationCounter
from mcdonalds_store.exceptions import NotFoundError


class OrderRepository:
    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}

    def save(self, order: Order) -> None:
        self._orders[order.id] = order

    def get(self, order_id: str) -> Order:
        try:
            return self._orders[order_id]
        except KeyError as exc:
            raise NotFoundError(f"Order not found: {order_id}") from exc

    def list_all(self) -> list[Order]:
        return list(self._orders.values())


class CounterTaskRepository:
    def __init__(self) -> None:
        self._tasks: dict[str, CounterTask] = {}

    def save(self, task: CounterTask) -> None:
        self._tasks[task.id] = task

    def get(self, task_id: str) -> CounterTask:
        try:
            return self._tasks[task_id]
        except KeyError as exc:
            raise NotFoundError(f"Counter task not found: {task_id}") from exc

    def list_all(self) -> list[CounterTask]:
        return list(self._tasks.values())


class PreparationCounterRepository:
    def __init__(self, counters: list[PreparationCounter] | None = None) -> None:
        counter_list = counters or [PreparationCounter(counter_type) for counter_type in CounterType]
        self._counters = {counter.type: counter for counter in counter_list}

    def dispatch(self, task: CounterTask) -> None:
        self.get(task.counter_type).assign_task(task)

    def get(self, counter_type: CounterType) -> PreparationCounter:
        try:
            return self._counters[counter_type]
        except KeyError as exc:
            raise NotFoundError(f"Preparation counter not found: {counter_type.value}") from exc

    def list_all(self) -> list[PreparationCounter]:
        return list(self._counters.values())
