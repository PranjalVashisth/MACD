from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable
from uuid import uuid4

from mcdonalds_store.exceptions import (
    InvalidCounterAssignmentError,
    InvalidOrderError,
    InvalidTaskTransitionError,
)


class CounterType(str, Enum):
    BURGER = "burger"
    BEVERAGE_DESSERT = "beverage_dessert"
    FRIES = "fries"


class OrderStatus(str, Enum):
    PLACED = "placed"
    IN_PROGRESS = "in_progress"
    READY = "ready"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    READY = "ready"


@dataclass(frozen=True)
class MenuItem:
    id: str
    name: str
    counter_type: CounterType


@dataclass(frozen=True)
class OrderLine:
    menu_item: MenuItem
    quantity: int


@dataclass
class CounterTask:
    order_id: str
    counter_type: CounterType
    lines: list[OrderLine]
    id: str = field(default_factory=lambda: str(uuid4()))
    status: TaskStatus = TaskStatus.PENDING

    def start(self) -> None:
        if self.status != TaskStatus.PENDING:
            raise InvalidTaskTransitionError(
                f"Task {self.id} cannot be started from {self.status.value}"
            )
        self.status = TaskStatus.IN_PROGRESS

    def complete(self) -> None:
        if self.status != TaskStatus.IN_PROGRESS:
            raise InvalidTaskTransitionError(
                f"Task {self.id} cannot be completed from {self.status.value}"
            )
        self.status = TaskStatus.READY


@dataclass
class PreparationCounter:
    type: CounterType
    _tasks: list[CounterTask] = field(default_factory=list)

    def assign_task(self, task: CounterTask) -> None:
        if task.counter_type != self.type:
            raise InvalidCounterAssignmentError(
                f"Cannot assign {task.counter_type.value} task to {self.type.value} counter"
            )
        self._tasks.append(task)

    def tasks(self) -> list[CounterTask]:
        return list(self._tasks)


@dataclass
class Order:
    lines: list[OrderLine]
    id: str = field(default_factory=lambda: str(uuid4()))
    status: OrderStatus = OrderStatus.PLACED
    tasks: list[CounterTask] = field(default_factory=list)

    def assign_tasks(self, tasks: Iterable[CounterTask]) -> None:
        task_list = list(tasks)
        if not task_list:
            raise InvalidOrderError("Order must have at least one counter task")
        self.tasks = task_list
        self.status = OrderStatus.IN_PROGRESS

    def refresh_status(self) -> None:
        if self.tasks and all(task.status == TaskStatus.READY for task in self.tasks):
            self.status = OrderStatus.READY
