from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from mcdonalds_store.bootstrap import build_store
from mcdonalds_store.catalog import MenuCatalog
from mcdonalds_store.exceptions import NotFoundError, StoreError
from mcdonalds_store.models import CounterTask, CounterType, Order

HOST = "127.0.0.1"
PORT = 8080

catalog = MenuCatalog.default()
store = build_store(catalog)


def serialize_task(task: CounterTask) -> dict[str, object]:
    return {
        "id": task.id,
        "short_id": task.id[:8],
        "order_id": task.order_id,
        "counter_type": task.counter_type.value,
        "status": task.status.value,
        "lines": [
            {
                "menu_item_id": line.menu_item.id,
                "item_name": line.menu_item.name,
                "quantity": line.quantity,
                "counter_type": line.menu_item.counter_type.value,
            }
            for line in task.lines
        ],
    }


def serialize_order(order: Order) -> dict[str, object]:
    return {
        "id": order.id,
        "short_id": order.id[:8],
        "status": order.status.value,
        "lines": [
            {
                "menu_item_id": line.menu_item.id,
                "item_name": line.menu_item.name,
                "quantity": line.quantity,
                "counter_type": line.menu_item.counter_type.value,
            }
            for line in order.lines
        ],
        "tasks": [serialize_task(task) for task in order.tasks],
    }


def serialize_counter_inboxes() -> list[dict[str, object]]:
    return [
        {
            "counter_type": counter_type.value,
            "tasks": [serialize_task(task) for task in store.counter_tasks(counter_type)],
        }
        for counter_type in CounterType
    ]


HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>McDonald's Store Management</title>
  <style>
    :root {
      --red: #be123c;
      --yellow: #facc15;
      --ink: #111827;
      --muted: #64748b;
      --line: #e5e7eb;
      --surface: #ffffff;
      --soft: #f8fafc;
      --ready: #15803d;
      --progress: #2563eb;
      --pending: #92400e;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--ink);
      background:
        linear-gradient(135deg, rgba(190,18,60,.08), rgba(250,204,21,.16)),
        #f8fafc;
    }
    header {
      min-height: 156px;
      padding: 28px clamp(20px, 5vw, 56px);
      color: white;
      background:
        linear-gradient(rgba(17,24,39,.72), rgba(17,24,39,.54)),
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1400' height='420' viewBox='0 0 1400 420'%3E%3Crect width='1400' height='420' fill='%23be123c'/%3E%3Cpath d='M0 330 C180 230 310 390 500 290 C700 185 820 335 1010 245 C1190 160 1300 220 1400 170 L1400 420 L0 420 Z' fill='%23facc15' fill-opacity='.95'/%3E%3Cpath d='M120 260 C230 80 300 80 410 260' stroke='%23facc15' stroke-width='34' fill='none' stroke-linecap='round'/%3E%3Cpath d='M250 260 C360 80 430 80 540 260' stroke='%23facc15' stroke-width='34' fill='none' stroke-linecap='round'/%3E%3Ccircle cx='1120' cy='120' r='64' fill='%23fff7ed' fill-opacity='.28'/%3E%3C/svg%3E");
      background-size: cover;
      background-position: center;
    }
    header h1 {
      margin: 0;
      font-size: clamp(30px, 5vw, 54px);
      letter-spacing: 0;
      line-height: 1.02;
    }
    header p {
      max-width: 720px;
      margin: 12px 0 0;
      font-size: 17px;
      line-height: 1.5;
      color: #fef3c7;
    }
    main {
      width: min(1180px, calc(100% - 32px));
      margin: -36px auto 40px;
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(320px, 420px);
      gap: 18px;
    }
    section, aside {
      background: var(--surface);
      border: 1px solid rgba(15, 23, 42, .08);
      border-radius: 8px;
      box-shadow: 0 18px 45px rgba(15, 23, 42, .08);
    }
    section { padding: 18px; }
    aside { padding: 18px; position: sticky; top: 18px; height: fit-content; }
    h2 {
      margin: 0 0 14px;
      font-size: 19px;
      letter-spacing: 0;
    }
    .menu-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
    }
    .menu-item {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      background: linear-gradient(180deg, white, #fff7ed);
    }
    .menu-item strong { display: block; font-size: 16px; }
    .menu-item span { color: var(--muted); font-size: 13px; }
    .stepper {
      display: grid;
      grid-template-columns: 36px 1fr 36px;
      gap: 8px;
      align-items: center;
      margin-top: 12px;
    }
    button {
      border: 0;
      border-radius: 8px;
      min-height: 38px;
      padding: 0 13px;
      font-weight: 700;
      cursor: pointer;
      background: var(--ink);
      color: white;
    }
    button.secondary { background: #e5e7eb; color: var(--ink); }
    button.primary { background: var(--red); }
    button:disabled { opacity: .42; cursor: not-allowed; }
    input {
      width: 100%;
      min-height: 38px;
      border: 1px solid var(--line);
      border-radius: 8px;
      text-align: center;
      font: inherit;
    }
    .cart-line, .task, .board-order {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      margin-top: 10px;
      background: var(--soft);
    }
    .cart-line {
      display: flex;
      justify-content: space-between;
      gap: 12px;
    }
    .actions { display: flex; gap: 10px; margin-top: 14px; flex-wrap: wrap; }
    .empty {
      color: var(--muted);
      border: 1px dashed #cbd5e1;
      border-radius: 8px;
      padding: 18px;
      text-align: center;
      background: #f8fafc;
    }
    .task-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    .pill {
      border-radius: 999px;
      padding: 4px 9px;
      font-size: 12px;
      font-weight: 800;
      color: white;
      text-transform: uppercase;
    }
    .pending { background: var(--pending); }
    .in_progress { background: var(--progress); }
    .ready { background: var(--ready); }
    .task ul { margin: 8px 0 0; padding-left: 18px; color: var(--muted); }
    .status-strip {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-bottom: 18px;
    }
    .metric {
      background: white;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
    }
    .metric span { display: block; color: var(--muted); font-size: 12px; }
    .metric strong { display: block; margin-top: 4px; font-size: 18px; }
    .toast {
      min-height: 22px;
      color: var(--red);
      font-weight: 700;
      margin-top: 10px;
    }
    @media (max-width: 850px) {
      main { grid-template-columns: 1fr; margin-top: -24px; }
      aside { position: static; }
      .status-strip { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>McDonald's Store Management</h1>
    <p>Interactive kiosk, counter routing, kitchen task lifecycle, and pickup board on the same in-memory domain service.</p>
  </header>
  <main>
    <section>
      <div class="status-strip">
        <div class="metric"><span>Current order</span><strong id="order-id">Not placed</strong></div>
        <div class="metric"><span>Order status</span><strong id="order-status">Cart open</strong></div>
        <div class="metric"><span>Ready orders</span><strong id="ready-count">0</strong></div>
      </div>
      <h2>Menu</h2>
      <div id="menu" class="menu-grid"></div>
      <div class="toast" id="message"></div>
      <h2 style="margin-top:22px">Kitchen Tasks</h2>
      <div id="tasks" class="empty">Place an order to create counter tasks.</div>
    </section>
    <aside>
      <h2>Cart</h2>
      <div id="cart"></div>
      <div class="actions">
        <button class="primary" onclick="placeOrder()">Place order</button>
        <button class="secondary" onclick="clearCart()">Clear</button>
      </div>
      <h2 style="margin-top:24px">Pickup Board</h2>
      <div id="pickup-board" class="empty">No ready orders yet.</div>
    </aside>
  </main>
  <script>
    const cart = {};
    let menu = [];
    let currentOrder = null;

    function counterLabel(value) {
      return value.replaceAll("_", "/").replace(/\\b\\w/g, c => c.toUpperCase());
    }

    function setMessage(message, isError = true) {
      const element = document.getElementById("message");
      element.textContent = message || "";
      element.style.color = isError ? "#be123c" : "#15803d";
    }

    async function request(path, options = {}) {
      const response = await fetch(path, {
        headers: { "Content-Type": "application/json" },
        ...options,
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.error || "Request failed");
      }
      return payload;
    }

    async function loadMenu() {
      menu = await request("/api/menu");
      renderMenu();
      renderCart();
      await refreshBoard();
    }

    function renderMenu() {
      const container = document.getElementById("menu");
      container.innerHTML = menu.map(item => `
        <div class="menu-item">
          <strong>${item.name}</strong>
          <span>${counterLabel(item.counter_type)} counter</span>
          <div class="stepper">
            <button class="secondary" onclick="adjust('${item.name}', -1)">-</button>
            <input aria-label="${item.name} quantity" value="${cart[item.name] || 0}" readonly>
            <button onclick="adjust('${item.name}', 1)">+</button>
          </div>
        </div>
      `).join("");
    }

    function adjust(itemName, delta) {
      cart[itemName] = Math.max(0, (cart[itemName] || 0) + delta);
      if (cart[itemName] === 0) delete cart[itemName];
      renderMenu();
      renderCart();
      setMessage("");
    }

    function renderCart() {
      const container = document.getElementById("cart");
      const lines = Object.entries(cart);
      if (!lines.length) {
        container.className = "empty";
        container.textContent = "Cart is empty.";
        return;
      }
      container.className = "";
      container.innerHTML = lines.map(([name, quantity]) => `
        <div class="cart-line"><span>${quantity}x ${name}</span><button class="secondary" onclick="removeItem('${name}')">Remove</button></div>
      `).join("");
    }

    function removeItem(itemName) {
      delete cart[itemName];
      renderMenu();
      renderCart();
    }

    function clearCart() {
      Object.keys(cart).forEach(key => delete cart[key]);
      renderMenu();
      renderCart();
      setMessage("");
    }

    async function placeOrder() {
      try {
        currentOrder = await request("/api/orders", {
          method: "POST",
          body: JSON.stringify({ items: cart }),
        });
        clearCart();
        setMessage(`Order ${currentOrder.short_id} placed successfully.`, false);
        renderOrder(currentOrder);
      } catch (error) {
        setMessage(error.message);
      }
    }

    function renderOrder(order) {
      document.getElementById("order-id").textContent = order.short_id;
      document.getElementById("order-status").textContent = order.status.toUpperCase();
      renderCounterInboxes();
    }

    async function renderCounterInboxes() {
      const inboxes = await request("/api/counters");
      const container = document.getElementById("tasks");
      container.className = "";
      container.innerHTML = inboxes.filter(inbox => inbox.tasks.length > 0).map(inbox => `
        <div class="task">
          <div class="task-head">
            <strong>${counterLabel(inbox.counter_type)} Counter Work</strong>
          </div>
          ${inbox.tasks.map(task => `
            <div class="task" style="box-shadow:none;margin-top:10px">
              <div class="task-head">
                <strong>${task.short_id}</strong>
                <span class="pill ${task.status}">${task.status.replace("_", " ")}</span>
              </div>
              <ul>${task.lines.map(line => `<li>${line.quantity}x ${line.item_name}</li>`).join("")}</ul>
              <div class="actions">
                <button onclick="taskAction('${task.id}', 'start')" ${task.status !== "pending" ? "disabled" : ""}>Start</button>
                <button class="primary" onclick="taskAction('${task.id}', 'complete')" ${task.status !== "in_progress" ? "disabled" : ""}>Complete</button>
              </div>
            </div>
          `).join("")}
        </div>
      `).join("") || '<div class="empty">Place an order to create counter tasks.</div>';
    }

    async function taskAction(taskId, action) {
      try {
        currentOrder = await request(`/api/tasks/${taskId}/${action}`, { method: "POST" });
        renderOrder(currentOrder);
        await refreshBoard();
        setMessage(action === "start" ? "Task started." : "Task completed.", false);
      } catch (error) {
        setMessage(error.message);
      }
    }

    async function refreshBoard() {
      const board = await request("/api/pickup-board");
      document.getElementById("ready-count").textContent = board.ready_orders.length;
      const container = document.getElementById("pickup-board");
      if (!board.ready_orders.length) {
        container.className = "empty";
        container.textContent = "No ready orders yet.";
        return;
      }
      container.className = "";
      container.innerHTML = board.ready_orders.map(orderId => `
        <div class="board-order"><strong>Order ${orderId.slice(0, 8)}</strong><br>Ready for pickup</div>
      `).join("");
    }

    loadMenu().catch(error => setMessage(error.message));
  </script>
</body>
</html>
"""


class StoreRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            self._send_html(HTML)
        elif path == "/api/menu":
            self._send_json(
                [
                    {"id": item.id, "name": item.name, "counter_type": item.counter_type.value}
                    for item in catalog.list_items()
                ]
            )
        elif path == "/api/pickup-board":
            self._send_json({"ready_orders": store.ready_orders()})
        elif path == "/api/counters":
            self._send_json(serialize_counter_inboxes())
        elif path.startswith("/api/orders/"):
            self._handle_get_order(path)
        else:
            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            if path == "/api/orders":
                payload = self._read_json()
                order = store.place_order(payload.get("items", {}))
                self._send_json(serialize_order(order), HTTPStatus.CREATED)
            elif path.startswith("/api/tasks/") and path.endswith("/start"):
                task_id = path.removeprefix("/api/tasks/").removesuffix("/start").strip("/")
                task = store.start_counter_task(task_id)
                self._send_json(serialize_order(store.get_order(task.order_id)))
            elif path.startswith("/api/tasks/") and path.endswith("/complete"):
                task_id = path.removeprefix("/api/tasks/").removesuffix("/complete").strip("/")
                order = store.complete_counter_task(task_id)
                self._send_json(serialize_order(order))
            else:
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
        except NotFoundError as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.NOT_FOUND)
        except StoreError as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON body"}, HTTPStatus.BAD_REQUEST)

    def log_message(self, format: str, *args: object) -> None:
        return

    def _handle_get_order(self, path: str) -> None:
        order_id = path.removeprefix("/api/orders/").strip("/")
        try:
            self._send_json(serialize_order(store.get_order(order_id)))
        except NotFoundError as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.NOT_FOUND)

    def _read_json(self) -> dict[str, object]:
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length == 0:
            return {}
        return json.loads(self.rfile.read(content_length).decode("utf-8"))

    def _send_html(self, body: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded_body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded_body)))
        self.end_headers()
        self.wfile.write(encoded_body)

    def _send_json(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded_body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded_body)))
        self.end_headers()
        self.wfile.write(encoded_body)


def run_server() -> None:
    server = ThreadingHTTPServer((HOST, PORT), StoreRequestHandler)
    print(f"Serving McDonald's Store Management at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
