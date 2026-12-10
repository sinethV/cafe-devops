import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, MENU, init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("app.DB_PATH", tmp_path / "cafe.db")
    monkeypatch.setattr("app.LOG_DIR", tmp_path / "logs")
    (tmp_path / "logs").mkdir()
    init_db()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_menu_page(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Cappuccino" in r.data
    assert b"Cafe DevOps" in r.data


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "healthy"


def test_metrics(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    assert b"cafe_http_requests_total" in r.data


def test_place_order(client):
    r = client.post("/orders", data={"customer": "Dara", "item_id": 2, "quantity": 2}, follow_redirects=True)
    assert r.status_code == 200
    assert b"Order placed" in r.data
    api = client.get("/api/orders").get_json()
    assert api["count"] == 1
    assert api["orders"][0]["item_name"] == "Cappuccino"
    assert api["orders"][0]["price"] * api["orders"][0]["quantity"] == 7.0


def test_complete_order(client):
    client.post("/orders", data={"customer": "Dara", "item_id": 1, "quantity": 1})
    client.post("/orders/1/complete")
    api = client.get("/api/orders").get_json()
    assert api["orders"][0]["status"] == "completed"


def test_invalid_item(client):
    r = client.post("/orders", data={"customer": "Dara", "item_id": 999, "quantity": 1}, follow_redirects=True)
    assert b"Invalid menu item" in r.data
