"""Repositório in-memory de pagamentos."""

from __future__ import annotations

from ddd_microservices.payments.domain.entities import Payment
from ddd_microservices.shared_kernel.ids import PaymentId


class InMemoryPaymentRepository:
    def __init__(self) -> None:
        self._items: dict[str, Payment] = {}
        self._by_order: dict[str, str] = {}

    def save(self, payment: Payment) -> None:
        self._items[payment.id.value] = payment
        self._by_order[payment.order_id] = payment.id.value

    def get(self, payment_id: PaymentId) -> Payment | None:
        return self._items.get(payment_id.value)

    def get_by_id_str(self, payment_id: str) -> Payment | None:
        return self._items.get(payment_id)

    def get_by_order_id(self, order_id: str) -> Payment | None:
        payment_id = self._by_order.get(order_id)
        if payment_id is None:
            return None
        return self._items.get(payment_id)

    def list_all(self) -> list[Payment]:
        return list(self._items.values())
