"""Cafe DevOps - Flask menu + orders dashboard with Prometheus metrics."""
import os
import sqlite3
import logging
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

APP_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DB_PATH", str(APP_DIR / "cafe.db")))
LOG_DIR = Path(os.getenv("LOG_DIR", str(APP_DIR / "logs")))
LOG_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "local-cafe-secret-change-me")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler(LOG_DIR / "cafe.log")],
)
logger = logging.getLogger("cafe")

ORDERS = Counter("cafe_orders_total", "Orders placed", ["item", "status"])
REVENUE = Counter("cafe_revenue_total", "Revenue in USD", ["item"])
REQUESTS = Counter("cafe_http_requests_total", "HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("cafe_http_request_duration_seconds", "HTTP request duration", ["endpoint"])
ACTIVE_ORDERS = Counter("cafe_active_orders", "All order attempts")

MENU = [
    {"id": 1, "name": "Espresso", "price": 2.5, "category": "Coffee"},
    {"id": 2, "name": "Cappuccino", "price": 3.5, "category": "Coffee"},
    {"id": 3, "name": "Latte", "price": 4.0, "category": "Coffee"},
    {"id": 4, "name": "Cold Brew", "price": 4.5, "category": "Coffee"},
    {"id": 5, "name": "Croissant", "price": 3.0, "category": "Bakery"},
    {"id": 6, "name": "Blueberry Muffin", "price": 3.25, "category": "Bakery"},
    {"id": 7, "name": "Green Tea", "price": 2.75, "category": "Tea"},
    {"id": 8, "name": "Iced Matcha", "price": 5.0, "category": "Tea"},
]


def connect_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT NOT NULL,
            item_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'placed',
            created_at TEXT NOT NULL
        )""")


@app.before_request
def start_timer():
    from time import perf_counter
    request._started_at = perf_counter()


@app.after_request
def record_metrics(response):
    from time import perf_counter
    endpoint = request.endpoint or "unknown"
    REQUESTS.labels(request.method, endpoint, str(response.status_code)).inc()
    if hasattr(request, "_started_at"):
        LATENCY.labels(endpoint).observe(perf_counter() - request._started_at)
    return response


@app.get("/health")
def health():
    try:
        with connect_db() as db:
            db.execute("SELECT 1")
        return jsonify(status="healthy", database="connected"), 200
    except sqlite3.Error:
        return jsonify(status="unhealthy"), 503


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.get("/")
def index():
    with connect_db() as db:
        orders = db.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 20").fetchall()
        total_orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        total_revenue = db.execute("SELECT COALESCE(SUM(price*quantity),0) FROM orders").fetchone()[0]
    return render_template(
        "index.html", menu=MENU, orders=orders,
        total_orders=total_orders, total_revenue=round(total_revenue, 2),
    )


@app.post("/orders")
def place_order():
    customer = request.form.get("customer", "").strip() or "Guest"
    item_id = int(request.form.get("item_id", 0))
    quantity = max(1, min(int(request.form.get("quantity", 1)), 10))
    item = next((m for m in MENU if m["id"] == item_id), None)
    if not item:
        flash("Invalid menu item.", "error")
        return redirect(url_for("index"))
    total = item["price"] * quantity
    with connect_db() as db:
        db.execute(
            "INSERT INTO orders(customer,item_id,item_name,price,quantity,status,created_at) VALUES(?,?,?,?,?,?,?)",
            (customer, item["id"], item["name"], item["price"], quantity, "placed",
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
    ORDERS.labels(item["name"], "placed").inc()
    REVENUE.labels(item["name"]).inc(total)
    ACTIVE_ORDERS.inc()
    logger.info("Order placed: %s x%d for %s ($%.2f)", item["name"], quantity, customer, total)
    flash(f"Order placed: {item['name']} x{quantity} — ${total:.2f}", "success")
    return redirect(url_for("index"))


@app.post("/orders/<int:order_id>/complete")
def complete_order(order_id):
    with connect_db() as db:
        cur = db.execute("UPDATE orders SET status='completed' WHERE id=?", (order_id,))
        if cur.rowcount == 0:
            abort(404)
        row = db.execute("SELECT item_name FROM orders WHERE id=?", (order_id,)).fetchone()
    ORDERS.labels(row["item_name"], "completed").inc()
    flash("Order marked complete.", "success")
    return redirect(url_for("index"))


@app.get("/api/orders")
def api_orders():
    with connect_db() as db:
        rows = db.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 100").fetchall()
    return jsonify(orders=[dict(r) for r in rows], count=len(rows))


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
