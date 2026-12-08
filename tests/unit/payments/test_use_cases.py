from __future__ import annotations

import pytest

from ddd_microservices.payments.application.commands import (
    CapturePaymentCommand,
    CreateChargeCommand,
)
from ddd_microservices.payments.application.use_cases import (
    CapturePaymentUseCase,
    CreateAndCaptureChargeUseCase,
    CreateChargeUseCase,
)
from ddd_microservices.payments.infrastructure.repository import InMemoryPaymentRepository
from ddd_microservices.shared_kernel.errors import NotFoundError
from ddd_microservices.shared_kernel.in_memory_bus import InMemoryEventBus


def _cmd(payment_id: str = "pay_1", order_id: str = "ord_1") -> CreateChargeCommand:
    return CreateChargeCommand(
        payment_id=payment_id,
        order_id=order_id,
        customer_id="cus_1",
        amount_cents=2000,
        currency="BRL",
    )


def test_create_charge() -> None:
    repo = InMemoryPaymentRepository()
    uc = CreateChargeUseCase(repo, InMemoryEventBus())
    payment = uc.execute(_cmd())
    assert payment.status.value == "pending"


def test_create_charge_is_idempotent_per_order() -> None:
    repo = InMemoryPaymentRepository()
    uc = CreateChargeUseCase(repo, InMemoryEventBus())
    p1 = uc.execute(_cmd("pay_1", "ord_1"))
    p2 = uc.execute(_cmd("pay_2", "ord_1"))
    assert p1.id.value == p2.id.value


def test_capture_publishes_event() -> None:
    repo = InMemoryPaymentRepository()
    bus = InMemoryEventBus()
    CreateChargeUseCase(repo, bus).execute(_cmd())
    payment = CapturePaymentUseCase(repo, bus).execute(CapturePaymentCommand(payment_id="pay_1"))
    assert payment.status.value == "captured"
    assert bus.published[-1].event_type == "payments.payment_captured"


def test_capture_missing_raises() -> None:
    uc = CapturePaymentUseCase(InMemoryPaymentRepository(), InMemoryEventBus())
    with pytest.raises(NotFoundError):
        uc.execute(CapturePaymentCommand(payment_id="nope"))


def test_create_and_capture() -> None:
    repo = InMemoryPaymentRepository()
    bus = InMemoryEventBus()
    uc = CreateAndCaptureChargeUseCase(repo, bus)
    payment = uc.execute(_cmd())
    assert payment.status.value == "captured"
    assert any(e.event_type == "payments.payment_captured" for e in bus.published)


def test_create_and_capture_is_idempotent() -> None:
    repo = InMemoryPaymentRepository()
    bus = InMemoryEventBus()
    uc = CreateAndCaptureChargeUseCase(repo, bus)
    uc.execute(_cmd())
    p2 = uc.execute(_cmd("pay_other", "ord_1"))
    assert p2.status.value == "captured"
