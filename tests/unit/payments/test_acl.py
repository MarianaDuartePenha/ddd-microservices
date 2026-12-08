from __future__ import annotations

import pytest

from ddd_microservices.payments.application.acl import translate_order_placed
from ddd_microservices.shared_kernel.errors import ValidationError
from ddd_microservices.shared_kernel.events import DomainEvent


def test_translate_order_placed_happy_path() -> None:
    event = DomainEvent(
        event_type="orders.order_placed",
        aggregate_id="ord_1",
        payload={
            "order_id": "ord_1",
            "customer_id": "cus_1",
            "total_cents": 3000,
            "currency": "BRL",
            "items": [{"sku": "A", "quantity": 1, "unit_price_cents": 3000}],
        },
    )
    cmd = translate_order_placed(event)
    assert cmd.order_id == "ord_1"
    assert cmd.customer_id == "cus_1"
    assert cmd.amount_cents == 3000
    assert cmd.currency == "BRL"
    assert cmd.payment_id.startswith("pay_")


def test_translate_rejects_unexpected_event() -> None:
    with pytest.raises(ValidationError):
        translate_order_placed(DomainEvent(event_type="x", aggregate_id="a", payload={}))


def test_translate_rejects_missing_amount() -> None:
    event = DomainEvent(
        event_type="orders.order_placed",
        aggregate_id="ord_1",
        payload={"order_id": "ord_1", "customer_id": "cus_1", "currency": "BRL"},
    )
    with pytest.raises(ValidationError):
        translate_order_placed(event)


def test_translate_ignores_extra_fields() -> None:
    event = DomainEvent(
        event_type="orders.order_placed",
        aggregate_id="ord_1",
        payload={
            "order_id": "ord_1",
            "customer_id": "cus_1",
            "total_cents": 100,
            "currency": "BRL",
            "customer_email": "nao-deveria-vazar@loja01.local",
            "shipping_address": "rua secreta",
        },
    )
    cmd = translate_order_placed(event)
    # O comando não carrega campos extras.
    assert not hasattr(cmd, "customer_email")
    assert not hasattr(cmd, "shipping_address")
