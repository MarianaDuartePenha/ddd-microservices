from __future__ import annotations

from fastapi.testclient import TestClient

from ddd_microservices.orders.interfaces.api import create_app


def test_create_and_get_order() -> None:
    client = TestClient(create_app())
    payload = {
        "order_id": "ord_http_1",
        "customer_id": "cus_1",
        "lines": [{"sku": "SKU1", "quantity": 1, "unit_price_cents": 1000, "currency": "BRL"}],
    }
    r = client.post("/orders", json=payload)
    assert r.status_code == 201
    body = r.json()
    assert body["order_id"] == "ord_http_1"
    assert body["status"] == "pending_payment"

    r2 = client.get("/orders/ord_http_1")
    assert r2.status_code == 200
    assert r2.json()["total_cents"] == 1000


def test_create_order_conflict() -> None:
    client = TestClient(create_app())
    payload = {
        "order_id": "ord_dup",
        "customer_id": "cus_1",
        "lines": [{"sku": "SKU1", "quantity": 1, "unit_price_cents": 1000, "currency": "BRL"}],
    }
    assert client.post("/orders", json=payload).status_code == 201
    r = client.post("/orders", json=payload)
    assert r.status_code == 409


def test_get_order_not_found() -> None:
    client = TestClient(create_app())
    assert client.get("/orders/nope").status_code == 404


def test_health() -> None:
    client = TestClient(create_app())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["service"] == "orders"
