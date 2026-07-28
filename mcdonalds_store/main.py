from __future__ import annotations

from mcdonalds_store.bootstrap import build_store
from mcdonalds_store.catalog import MenuCatalog
from mcdonalds_store.exceptions import StoreError
from mcdonalds_store.models import CounterTask, CounterType, Order, TaskStatus
from mcdonalds_store.services import StoreManagementSystem


def format_task(task: CounterTask) -> str:
    lines = ", ".join(f"{line.quantity}x {line.menu_item.name}" for line in task.lines)
    return f"Task {task.id[:8]} -> {task.counter_type.value} [{task.status.value}]: {lines}"


def read_number(prompt: str) -> int | None:
    raw_value = input(prompt).strip()
    try:
        return int(raw_value)
    except ValueError:
        print("Please enter a valid number.")
        return None


def show_menu(catalog: MenuCatalog) -> None:
    print("\nMenu:")
    for index, item in enumerate(catalog.list_items(), start=1):
        print(f"{index}. {item.name}")


def show_cart(cart: dict[str, int]) -> None:
    print("\nCurrent cart:")
    if not cart:
        print("(empty)")
        return

    for item_name, quantity in cart.items():
        print(f"- {quantity}x {item_name}")


def collect_cart(catalog: MenuCatalog) -> dict[str, int] | None:
    cart: dict[str, int] = {}
    menu_items = catalog.list_items()

    while True:
        print("\n=== McDonald's Kiosk ===")
        show_menu(catalog)
        print("\nOptions: select item number, P to place order, C to cancel")
        choice = input("Select item: ").strip().lower()

        if choice == "c":
            print("Order cancelled.")
            return None

        if choice == "p":
            if cart:
                return cart
            print("Cart is empty. Add at least one item before placing the order.")
            continue

        try:
            item_index = int(choice)
        except ValueError:
            print("Please enter a menu number, P to place, or C to cancel.")
            continue

        if item_index < 1 or item_index > len(menu_items):
            print("Invalid menu number.")
            continue

        quantity = read_number("Quantity: ")
        if quantity is None:
            continue
        if quantity <= 0:
            print("Quantity must be greater than zero.")
            continue

        item_name = menu_items[item_index - 1].name
        cart[item_name] = cart.get(item_name, 0) + quantity
        show_cart(cart)

        next_action = input("\nAdd another item? [Y/n/place/cancel]: ").strip().lower()
        if next_action in {"n", "p", "place"}:
            return cart
        if next_action in {"c", "cancel"}:
            print("Order cancelled.")
            return None


def show_counter_tasks(tasks: list[CounterTask]) -> None:
    print("\nCounter tasks:")
    for task in tasks:
        print(format_task(task))


def counter_label(counter_type: CounterType) -> str:
    return counter_type.value.replace("_", "/").title()


def show_counter_inboxes(store: StoreManagementSystem) -> list[CounterTask]:
    print("\nKitchen Tasks:")
    selectable_tasks: list[CounterTask] = []
    for counter_type in CounterType:
        counter_tasks = store.counter_tasks(counter_type)
        if not counter_tasks:
            continue
        print(f"\n{counter_label(counter_type)} Counter Work:")
        for task in counter_tasks:
            selectable_tasks.append(task)
            print(f"{len(selectable_tasks)}. {task.status.value.upper()} - {task.id[:8]}")
    return selectable_tasks


def show_order_progress(store: StoreManagementSystem, order: Order) -> None:
    current_order = store.get_order(order.id)
    print(f"\nOrder status: {current_order.status.value.upper()}")
    print(f"Pickup board: {[order_id[:8] for order_id in store.ready_orders()]}")

    if store.ready_orders():
        print("\n=== PICKUP BOARD ===")
        for order_id in store.ready_orders():
            print(f"Order {order_id[:8]} is ready for pickup!")


def run_kitchen_flow(store: StoreManagementSystem, order: Order) -> None:
    while True:
        current_order = store.get_order(order.id)
        if all(task.status == TaskStatus.READY for task in current_order.tasks):
            return

        selectable_tasks = show_counter_inboxes(store)
        selected_task = read_number("\nSelect task: ")
        if selected_task is None:
            continue
        if selected_task < 1 or selected_task > len(selectable_tasks):
            print("Invalid task choice.")
            continue

        task = selectable_tasks[selected_task - 1]
        print("\nActions:")
        print("1. Start task")
        print("2. Complete task")
        action = read_number("Select action: ")
        if action is None:
            continue

        try:
            if action == 1:
                store.start_counter_task(task.id)
            elif action == 2:
                store.complete_counter_task(task.id)
            else:
                print("Invalid lifecycle action.")
                continue
        except StoreError as exc:
            print(f"Cannot perform action: {exc}")
            continue

        show_order_progress(store, order)
        if all(task.status == TaskStatus.READY for task in store.get_order(order.id).tasks):
            return


def run_demo() -> None:
    catalog = MenuCatalog.default()
    store = build_store(catalog)

    cart = collect_cart(catalog)
    if cart is None:
        return

    try:
        order = store.place_order(cart)
    except StoreError as exc:
        print(f"Could not place order: {exc}")
        return

    print(f"\nOrder {order.id[:8]} placed successfully.")
    show_counter_tasks(order.tasks)
    run_kitchen_flow(store, order)


if __name__ == "__main__":
    run_demo()
