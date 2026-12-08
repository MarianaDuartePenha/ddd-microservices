from __future__ import annotations

import pytest

from ddd_microservices.orders.application.acl import translate_payment_captured
from ddd_microservices.shared_kernel.errors import ValidationError
from ddd_microservices.shared_kernel.events import DomainEvent


def test_translate_payment_captured_happy_path() -> None:
    event = DomainEvent(
        event_type="payments.payment_captured",
        aggregate_id="pay_1",
        payload={"order_id": "ord_1", "payment_id": "pay_1", "status": "captured"},
    )
    cmd = translate_payment_captured(event)
    assert cmd.order_id == "ord_1"
    assert cmd.payment_id == "pay_1"


def test_translate_rejects_unexpected_event() -> None:
    event = DomainEvent(event_type="payments.other", aggregate_id="x", payload={})
    with pytest.raises(ValidationError):
        translate_payment_captured(event)


def test_translate_rejects_missing_field() -> None:
    event = DomainEvent(
        event_type="payments.payment_captured",
        aggregate_id="pay_1",
        payload={"order_id": "ord_1", "status": "captured"},
    )
    with pytest.raises(ValidationError):
        translate_payment_captured(event)


def test_translate_rejects_non_captured_status() -> None:
    event = DomainEvent(
        event_type="payments.payment_captured",
        aggregate_id="pay_1",
        payload={"order_id": "ord_1", "payment_id": "pay_1", "status": "failed"},
    )
    with pytest.raises(ValidationError):
        translate_payment_captured(event)


def test_translate_ignores_extra_fields_from_external_context() -> None:
    # Campos extras (incluindo customer_id) são ignorados pela ACL.
    event = DomainEvent(
        event_type="payments.payment_captured",
        aggregate_id="pay_1",
        payload={
            "order_id": "ord_1",
            "payment_id": "pay_1",
            "status": "captured",
            "customer_id": "cus_LEAK",
            "internal_note": "should not cross",
        },
    )
    cmd = translate_payment_captured(event)
    assert cmd.order_id == "ord_1"
    assert not hasattr(cmd, "customer_id")
