from __future__ import annotations

import pytest

from ddd_microservices.orders.domain.entities import Order, OrderLine, OrderStatus
from ddd_microservices.orders.domain.events import ORDER_PLACED, order_placed_event
from ddd_microservices.shared_kernel.errors import DomainError, ValidationError
from ddd_microservices.shared_kernel.ids import CustomerId, OrderId
from ddd_microservices.shared_kernel.money import Money


def _order() -> Order:
    return Order(
        id=OrderId("ord_1"),
        customer_id=CustomerId("cus_1"),
        lines=[OrderLine(sku="SKU-1", quantity=2, unit_price=Money(1000, "BRL"))],
    )


def test_order_computes_total() -> None:
    order = _order()
    assert order.total == Money(2000, "BRL")
    assert order.status == OrderStatus.PENDING_PAYMENT


def test_order_rejects_empty_lines() -> None:
    with pytest.raises(ValidationError):
        Order(id=OrderId("o"), customer_id=CustomerId("c"), lines=[])


def test_order_rejects_mixed_currency() -> None:
    with pytest.raises(ValidationError):
        Order(
            id=OrderId("o"),
            customer_id=CustomerId("c"),
            lines=[
                OrderLine("A", 1, Money(100, "BRL")),
                OrderLine("B", 1, Money(100, "USD")),
            ],
        )


def test_confirm_order() -> None:
    order = _order()
    order.confirm("pay_1")
    assert order.status == OrderStatus.CONFIRMED
    assert order.payment_id == "pay_1"


def test_confirm_order_is_idempotent_for_same_payment() -> None:
    order = _order()
    order.confirm("pay_1")
    order.confirm("pay_1")
    assert order.status == OrderStatus.CONFIRMED


def test_confirm_order_rejects_different_payment() -> None:
    order = _order()
    order.confirm("pay_1")
    with pytest.raises(DomainError):
        order.confirm("pay_2")


def test_confirm_cancelled_order_fails() -> None:
    order = _order()
    order.cancel()
    with pytest.raises(DomainError):
        order.confirm("pay_1")


def test_cancel_confirmed_order_fails() -> None:
    order = _order()
    order.confirm("pay_1")
    with pytest.raises(DomainError):
        order.cancel()


def test_cancel_is_idempotent() -> None:
    order = _order()
    order.cancel()
    order.cancel()
    assert order.status == OrderStatus.CANCELLED


def test_order_placed_event_payload() -> None:
    event = order_placed_event(_order())
    assert event.event_type == ORDER_PLACED
    assert event.aggregate_id == "ord_1"
    assert event.payload["total_cents"] == 2000
    assert event.payload["customer_id"] == "cus_1"
