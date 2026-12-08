"""Eventos do contexto de pagamentos."""

from __future__ import annotations

from ddd_microservices.payments.domain.entities import Payment
from ddd_microservices.shared_kernel.events import DomainEvent

PAYMENT_CAPTURED = "payments.payment_captured"
PAYMENT_FAILED = "payments.payment_failed"


def payment_captured_event(payment: Payment) -> DomainEvent:
    return DomainEvent(
        event_type=PAYMENT_CAPTURED,
        aggregate_id=payment.id.value,
        payload={
            "payment_id": payment.id.value,
            "order_id": payment.order_id,
            "customer_id": payment.customer_id.value,
            "amount_cents": payment.amount.amount_cents,
            "currency": payment.amount.currency,
            "status": payment.status.value,
        },
    )
