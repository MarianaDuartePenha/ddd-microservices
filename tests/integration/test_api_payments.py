from __future__ import annotations

from fastapi.testclient import TestClient

from ddd_microservices.payments.interfaces.api import create_app


def _payload(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "payment_id": "pay_http_1",
        "order_id": "ord_1",
        "customer_id": "cus_1",
        "amount_cents": 1500,
        "currency": "BRL",
    }
    base.update(overrides)
    return base


def test_create_capture_get_charge() -> None:
    client = TestClient(create_app())
    r = client.post("/charges", json=_payload())
    assert r.status_code == 201
    assert r.json()["status"] == "pending"

    r2 = client.post("/charges/pay_http_1/capture")
    assert r2.status_code == 200
    assert r2.json()["status"] == "captured"

    r3 = client.get("/charges/pay_http_1")
    assert r3.status_code == 200
    assert r3.json()["amount_cents"] == 1500


def test_capture_not_found() -> None:
    client = TestClient(create_app())
    assert client.post("/charges/nope/capture").status_code == 404


def test_get_not_found() -> None:
    client = TestClient(create_app())
    assert client.get("/charges/nope").status_code == 404


def test_health() -> None:
    client = TestClient(create_app())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["service"] == "payments"
