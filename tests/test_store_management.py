import pytest

from mcdonalds_store.catalog import MenuCatalog
from mcdonalds_store.exceptions import (
    InvalidCounterAssignmentError,
    InvalidOrderError,
    InvalidTaskTransitionError,
    NotFoundError,
    UnknownMenuItemError,
)
from mcdonalds_store.models import CounterTask, CounterType, MenuItem, OrderStatus, TaskStatus
from mcdonalds_store.models import OrderLine, PreparationCounter
from mcdonalds_store.repositories import (
    CounterTaskRepository,
    OrderRepository,
    PreparationCounterRepository,
)
from mcdonalds_store.services import StoreManagementSystem
from mcdonalds_store.services import OrderRouter, PickupBoard


def test_order_is_routed_to_required_counters() -> None:
    store = StoreManagementSystem.default()

    order = store.place_order({"Big Mac": 1, "Coke": 2, "Fries": 1})

    assert order.status == OrderStatus.IN_PROGRESS
    assert {task.counter_type for task in order.tasks} == {
        CounterType.BURGER,
        CounterType.BEVERAGE_DESSERT,
        CounterType.FRIES,
    }
    assert len(store.counter_tasks(CounterType.BURGER)) == 1
    assert len(store.counter_tasks(CounterType.BEVERAGE_DESSERT)) == 1
    assert len(store.counter_tasks(CounterType.FRIES)) == 1
    fries_task = store.counter_tasks(CounterType.FRIES)[0]
    assert fries_task.lines[0].quantity == 1


def test_counter_tasks_are_dispatched_to_the_correct_counter_inbox() -> None:
    store = StoreManagementSystem.default()

    order = store.place_order({"Big Mac": 1, "Coke": 1, "Ice Cream": 1, "Fries": 1})

    burger_tasks = store.counter_tasks(CounterType.BURGER)
    beverage_tasks = store.counter_tasks(CounterType.BEVERAGE_DESSERT)
    fries_tasks = store.counter_tasks(CounterType.FRIES)

    assert [task.counter_type for task in burger_tasks] == [CounterType.BURGER]
    assert [task.counter_type for task in beverage_tasks] == [CounterType.BEVERAGE_DESSERT]
    assert [task.counter_type for task in fries_tasks] == [CounterType.FRIES]
    assert burger_tasks[0] in order.tasks
    assert beverage_tasks[0] in order.tasks
    assert fries_tasks[0] in order.tasks
    assert {line.menu_item.name for line in beverage_tasks[0].lines} == {"Coke", "Ice Cream"}


def test_counter_rejects_task_for_a_different_counter() -> None:
    burger_counter = PreparationCounter(CounterType.BURGER)
    coke = MenuItem("coke", "Coke", CounterType.BEVERAGE_DESSERT)
    beverage_task = CounterTask(
        order_id="order-1",
        counter_type=CounterType.BEVERAGE_DESSERT,
        lines=[
            OrderLine(
                menu_item=coke,
                quantity=1,
            )
        ],
    )

    with pytest.raises(InvalidCounterAssignmentError, match="Cannot assign"):
        burger_counter.assign_task(beverage_task)


def test_menu_items_have_stable_ids() -> None:
    catalog = MenuCatalog.default()

    assert catalog.get("Big Mac").id == "big_mac"
    assert catalog.get("Coke").id == "coke"
    assert catalog.get("Ice Cream").id == "ice_cream"
    assert catalog.get("Fries").id == "fries"


def test_order_line_references_menu_item_from_catalog() -> None:
    catalog = MenuCatalog.default()
    store = StoreManagementSystem(
        catalog=catalog,
        order_repository=OrderRepository(),
        task_repository=CounterTaskRepository(),
        counter_repository=PreparationCounterRepository(),
        router=OrderRouter(),
        pickup_board=PickupBoard(),
    )

    order = store.place_order({"Big Mac": 2})

    assert order.lines[0].menu_item is catalog.get("Big Mac")
    assert order.lines[0].menu_item.id == "big_mac"
    assert order.lines[0].menu_item.name == "Big Mac"
    assert order.lines[0].menu_item.counter_type == CounterType.BURGER
    assert order.lines[0].quantity == 2


def test_order_is_not_ready_until_all_counter_tasks_are_complete() -> None:
    store = StoreManagementSystem.default()
    order = store.place_order({"Big Mac": 1, "Coke": 1})

    burger_task = store.counter_tasks(CounterType.BURGER)[0]
    store.start_counter_task(burger_task.id)
    store.complete_counter_task(burger_task.id)

    assert store.get_order(order.id).status == OrderStatus.IN_PROGRESS
    assert store.ready_orders() == []

    beverage_task = store.counter_tasks(CounterType.BEVERAGE_DESSERT)[0]
    store.start_counter_task(beverage_task.id)
    store.complete_counter_task(beverage_task.id)

    assert store.get_order(order.id).status == OrderStatus.READY
    assert store.ready_orders() == [order.id]


def test_items_for_same_counter_are_grouped_into_one_task() -> None:
    store = StoreManagementSystem.default()

    order = store.place_order({"Coke": 1, "Ice Cream": 2, "McFlurry": 1})

    assert len(order.tasks) == 1
    task = order.tasks[0]
    assert task.counter_type == CounterType.BEVERAGE_DESSERT
    assert {line.menu_item.name for line in task.lines} == {"Coke", "Ice Cream", "McFlurry"}


def test_task_can_be_started_before_completion() -> None:
    store = StoreManagementSystem.default()
    order = store.place_order({"Cheeseburger": 1})
    task = order.tasks[0]

    store.start_counter_task(task.id)
    assert task.status == TaskStatus.IN_PROGRESS

    store.complete_counter_task(task.id)
    assert task.status == TaskStatus.READY
    assert store.get_order(order.id).status == OrderStatus.READY


def test_invalid_order_input_is_rejected() -> None:
    store = StoreManagementSystem.default()

    with pytest.raises(InvalidOrderError, match="at least one item"):
        store.place_order({})

    with pytest.raises(UnknownMenuItemError, match="Unknown menu item"):
        store.place_order({"Pizza": 1})

    with pytest.raises(InvalidOrderError, match="Quantity must be positive"):
        store.place_order({"Big Mac": 0})

    with pytest.raises(InvalidOrderError, match="Quantity must be positive"):
        store.place_order({"Big Mac": -1})


def test_ready_order_is_displayed_only_once() -> None:
    store = StoreManagementSystem.default()
    order = store.place_order({"Big Mac": 1})
    task = order.tasks[0]

    store.start_counter_task(task.id)
    store.complete_counter_task(task.id)

    assert store.ready_orders() == [order.id]
    with pytest.raises(InvalidTaskTransitionError, match="cannot be completed from ready"):
        store.complete_counter_task(task.id)
    assert store.ready_orders() == [order.id]


def test_task_must_be_started_before_it_can_be_completed() -> None:
    store = StoreManagementSystem.default()
    order = store.place_order({"Big Mac": 1})
    task = order.tasks[0]

    with pytest.raises(InvalidTaskTransitionError, match="cannot be completed from pending"):
        store.complete_counter_task(task.id)

    assert task.status == TaskStatus.PENDING
    assert store.get_order(order.id).status == OrderStatus.IN_PROGRESS
    assert store.ready_orders() == []


def test_unknown_task_completion_is_rejected() -> None:
    store = StoreManagementSystem.default()

    with pytest.raises(NotFoundError, match="Counter task not found"):
        store.complete_counter_task("missing-task")


def test_multiple_orders_are_independent() -> None:
    store = StoreManagementSystem.default()
    first_order = store.place_order({"Big Mac": 1})
    second_order = store.place_order({"Coke": 1})

    first_task = first_order.tasks[0]
    store.start_counter_task(first_task.id)
    store.complete_counter_task(first_task.id)

    assert store.get_order(first_order.id).status == OrderStatus.READY
    assert store.get_order(second_order.id).status == OrderStatus.IN_PROGRESS
    assert store.ready_orders() == [first_order.id]


def test_menu_catalog_can_route_new_items_without_service_changes() -> None:
    store = StoreManagementSystem(
        catalog=MenuCatalog([MenuItem("apple_pie", "Apple Pie", CounterType.BEVERAGE_DESSERT)]),
        order_repository=OrderRepository(),
        task_repository=CounterTaskRepository(),
        counter_repository=PreparationCounterRepository(),
        router=OrderRouter(),
        pickup_board=PickupBoard(),
    )

    order = store.place_order({"Apple Pie": 2})

    assert len(order.tasks) == 1
    assert order.tasks[0].counter_type == CounterType.BEVERAGE_DESSERT
    assert order.tasks[0].lines[0].menu_item.id == "apple_pie"
    assert order.tasks[0].lines[0].quantity == 2
