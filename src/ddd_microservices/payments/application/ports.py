"""Portas do contexto de pagamentos."""

from __future__ import annotations

from typing import Protocol

from ddd_microservices.payments.domain.entities import Payment
from ddd_microservices.shared_kernel.ids import PaymentId


class PaymentRepository(Protocol):
    def save(self, payment: Payment) -> None: ...

    def get(self, payment_id: PaymentId) -> Payment | None: ...

    def get_by_id_str(self, payment_id: str) -> Payment | None: ...

    def get_by_order_id(self, order_id: str) -> Payment | None: ...
