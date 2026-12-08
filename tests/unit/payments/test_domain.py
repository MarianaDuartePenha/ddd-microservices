from __future__ import annotations

import pytest

from ddd_microservices.payments.domain.entities import Payment, PaymentStatus
from ddd_microservices.payments.domain.events import PAYMENT_CAPTURED, payment_captured_event
from ddd_microservices.shared_kernel.errors import DomainError, ValidationError
from ddd_microservices.shared_kernel.ids import CustomerId, PaymentId
from ddd_microservices.shared_kernel.money import Money


def _payment() -> Payment:
    return Payment(
        id=PaymentId("pay_1"),
        order_id="ord_1",
        customer_id=CustomerId("cus_1"),
        amount=Money(2000, "BRL"),
    )


def test_payment_starts_pending() -> None:
    p = _payment()
    assert p.status == PaymentStatus.PENDING


def test_capture_payment() -> None:
    p = _payment()
    p.capture()
    assert p.status == PaymentStatus.CAPTURED


def test_capture_is_idempotent() -> None:
    p = _payment()
    p.capture()
    p.capture()
    assert p.status == PaymentStatus.CAPTURED


def test_fail_payment() -> None:
    p = _payment()
    p.fail("gateway timeout")
    assert p.status == PaymentStatus.FAILED


def test_cannot_fail_captured() -> None:
    p = _payment()
    p.capture()
    with pytest.raises(DomainError):
        p.fail("x")


def test_cannot_capture_failed() -> None:
    p = _payment()
    p.fail("x")
    with pytest.raises(DomainError):
        p.capture()


def test_rejects_non_positive_amount() -> None:
    with pytest.raises(ValidationError):
        Payment(
            id=PaymentId("p"),
            order_id="o",
            customer_id=CustomerId("c"),
            amount=Money(0, "BRL"),
        )


def test_rejects_empty_order_id() -> None:
    with pytest.raises(ValidationError):
        Payment(
            id=PaymentId("p"),
            order_id="",
            customer_id=CustomerId("c"),
            amount=Money(100, "BRL"),
        )


def test_payment_captured_event() -> None:
    p = _payment()
    p.capture()
    event = payment_captured_event(p)
    assert event.event_type == PAYMENT_CAPTURED
    assert event.payload["order_id"] == "ord_1"
    assert event.payload["status"] == "captured"
