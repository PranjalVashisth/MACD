# McDonald's Store Management System

This is a small in-memory store management system for a single McDonald's store. It accepts kiosk orders, routes items to the correct preparation counters, tracks each counter's work, and displays an order on the pickup board only when all required counter work is complete.

## 1. Problem & Approach

The core problem is order coordination across multiple counters. A single order can contain burgers, drinks, desserts, and fries, and each counter can finish at a different time.

The submission will be considered successful if:

- A kiosk can place an order with one or more valid menu items.
- Items are routed to the correct counter based on a configurable menu catalog.
- Multiple items for the same counter are grouped into one counter task.
- An order with work at multiple counters remains in progress until all tasks are ready.
- The pickup board displays the order only after the full order is ready.
- Invalid order input is rejected clearly.
- The workflow is demonstrated through `main()` and covered by unit tests.

Assumptions:

- Inventory is infinite, as required.
- Payment, pricing, discounts, and customer identity are out of scope.
- One counter task per order per counter is enough for this exercise.
- Everything is process-local and in memory.

## 2. Solution / Architecture

Implemented flow:

```text
Kiosk input
  |
  v
StoreManagementSystem.place_order()
  |
  +--> MenuCatalog validates item names and maps each item to a counter
  |
  +--> OrderRouter groups order lines by counter
  |
  +--> CounterTaskRepository stores counter tasks in memory
  |
  +--> PreparationCounterRepository dispatches each task to its counter inbox
  |
  v
PreparationCounter exposes pending/in-progress work
  |
  v
Counter starts/completes task
  |
  v
Order refreshes status
  |
  v
PickupBoard displays order when every task is ready
```

The code keeps responsibilities separate:

- `MenuCatalog`: owns menu items and item-to-counter routing metadata.
- `OrderRouter`: converts an order into counter tasks.
- `StoreManagementSystem`: application service coordinating use cases.
- `PreparationCounter`: owns the work inbox for a kitchen counter.
- `OrderRepository`, `CounterTaskRepository`, and `PreparationCounterRepository`: in-memory persistence and counter dispatch.
- `PickupBoard`: stores ready order IDs for display.
- Domain models in `models.py`: order, order lines, counter tasks, statuses.
- Domain exceptions in `exceptions.py`: expected business failures such as invalid orders, missing records, and invalid task transitions.

## 3. What I Implemented

- In-memory kiosk order placement.
- Menu validation for known items and positive quantities.
- Extensible item-to-counter mapping through `MenuCatalog`.
- Counter task creation grouped by `CounterType`.
- Dispatch of each counter task into the appropriate `PreparationCounter` inbox.
- Explicit task lifecycle: `PENDING`, `IN_PROGRESS`, `READY`.
- Explicit order lifecycle: `PLACED`, `IN_PROGRESS`, `READY`.
- Domain-specific exceptions for expected failures.
- Pickup board updates only when all order tasks are complete.
- Runnable demonstration through `python -m mcdonalds_store.main`.
- Unit tests for routing, grouping, validation, state transitions, and board display.

## 4. Key Engineering Decisions

Decision: In-memory storage with optional local web adapter.
Why: The problem allows in-memory state and does not require a production API. The project includes a thin localhost web UI for demo convenience, but the domain logic remains independent of presentation.
Trade-off: The implementation is easy to run and explain, but state is lost when the process exits.

Decision: Use domain objects plus a small application service.
Why: The assessment prioritizes OOP and clean code, so the design makes order, task, counter, and board responsibilities explicit.
Trade-off: A single script would be shorter, but harder to test and extend.

Decision: Route through menu metadata instead of hard-coded `if` statements in order placement.
Why: Adding a new item or moving an item to another counter should not require changing kiosk or order logic.
Trade-off: For a tiny menu, direct conditionals would work, but would age poorly.

Decision: One task per order per counter.
Why: This matches the requirement that each counter receives the relevant part of the order.
Trade-off: A production kitchen might split tasks by station capacity, preparation time, or batching rules.

Decision: Model preparation counters explicitly.
Why: A burger task should be discoverable through the burger counter, not only attached to the order. `PreparationCounterRepository.dispatch()` sends each task to the correct counter inbox.
Trade-off: Adds one small domain object, but directly represents the kitchen workflow.

Decision: Require counter work to start before completion.
Why: The assessment emphasizes explicit lifecycle modelling, so the legal task transition is `PENDING -> IN_PROGRESS -> READY`.
Trade-off: This is slightly stricter than a minimal demo, but it makes the state machine easier to defend.

## 5. Core Components

| Component | Purpose |
|-----------|---------|
| `Order` | Represents the customer order and derives readiness from its tasks. |
| `OrderLine` | Represents the selected `MenuItem` object and order-specific quantity. |
| `CounterTask` | Represents the work assigned to one counter for one order. |
| `PreparationCounter` | Represents a kitchen counter and the tasks assigned to it. |
| `CounterType` | Defines supported counters. |
| `MenuCatalog` | Validates items and provides stable `MenuItem` objects with IDs and counter routing. |
| `OrderRouter` | Groups lines by counter and creates tasks. |
| `PickupBoard` | Tracks orders ready for pickup. |
| `StoreManagementSystem` | Coordinates kiosk and counter workflows. |
| Domain exceptions | Distinguish expected business errors from generic programming failures. |

## 6. Edge Cases & Failure Handling

Implemented:

- Empty orders are rejected.
- Unknown menu items are rejected.
- Zero or negative quantities are rejected.
- Starting a task that is not pending is rejected.
- Completing a task before it is started is rejected.
- Completing an already ready task is rejected.
- Completing an unknown task is rejected.
- The pickup board does not duplicate ready orders.
- Partial completion does not mark the order ready.

Current limitation:

- The in-memory repositories are not thread-safe. That is acceptable for this CLI assessment, but production would require transactional storage or explicit synchronization.

## 7. Running & Demonstrating

No runtime application dependencies are required beyond Python 3.10+. `pytest` is used for tests.

Set up a local virtual environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Run the local web UI on port 8080 with one command:

```bash
make demo
```

Then open:

```text
http://127.0.0.1:8080
```

You can also run the same web UI explicitly:

```bash
make web
```

Run the terminal CLI:

```bash
make cli
```

Or run the CLI module directly:

```bash
.venv/bin/python -m mcdonalds_store.main
```

Run tests:

```bash
.venv/bin/python -m pytest
```

Or:

```bash
make test
```

Interactive web/CLI behavior:

1. Shows a numbered kiosk menu.
2. Lets the user add items and quantities to a cart.
3. Places the order through `StoreManagementSystem.place_order()`.
4. Shows the generated counter tasks.
5. Lets the user start and complete kitchen tasks.
6. Shows the order on the pickup board only after all counter tasks are ready.

## 8. Tests & Verification

Final test result:

```text
14 passed
```

Verified:

- Orders route to all required counters.
- Counter tasks are dispatched to the correct counter inbox.
- A counter rejects work meant for another counter.
- Orders with multiple counters are not ready after partial completion.
- Orders become ready after all counter tasks complete.
- Items for the same counter are grouped into one task.
- Counter task lifecycle supports start and complete.
- Invalid input is rejected.
- Order lines reference the `MenuItem` object resolved from the catalog.
- Unknown task completion is rejected.
- Multiple independent orders do not affect each other.
- Custom menu routing can be added without service changes.
- Ready orders are displayed only once.

## 9. Limitations & Production Evolution

For the assessment, I intentionally used in-memory repositories and synchronous preparation flows to keep the solution runnable and focused on the required OOP behavior.

For production, I would evolve this by:

1. Replacing in-memory repositories with a transactional database so orders and tasks survive process restarts.
2. Adding concurrency controls so two counter operators cannot complete or update the same task inconsistently.
3. Introducing durable events or a queue only if kitchen display systems and pickup boards become separate processes.
4. Adding structured logs and metrics for order throughput, task completion time, and stuck orders.
5. Adding an API or UI layer only when there is a real kiosk/counter/board client to integrate.

## 10. If I Had More Time

1. Add timestamps to orders and tasks for operational visibility.
2. Add repository interfaces only if a second persistence implementation is introduced.
3. Add idempotent completion semantics if retried API clients are introduced later.
4. Add a database-backed repository for multi-process production deployment.
