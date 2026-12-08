"""Entidades e regras do contexto de pagamentos.

Este módulo NÃO importa nada do contexto de orders.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from ddd_microservices.shared_kernel.errors import DomainError, ValidationError
from ddd_microservices.shared_kernel.ids import CustomerId, PaymentId
from ddd_microservices.shared_kernel.money import Money


class PaymentStatus(StrEnum):
    PENDING = "pending"
    CAPTURED = "captured"
    FAILED = "failed"


@dataclass(slots=True)
class Payment:
    id: PaymentId
    order_id: str
    customer_id: CustomerId
    amount: Money
    status: PaymentStatus = PaymentStatus.PENDING

    def __post_init__(self) -> None:
        if not self.order_id or len(self.order_id) > 64:
            raise ValidationError("order_id inválido")
        if self.amount.amount_cents <= 0:
            raise ValidationError("valor do pagamento deve ser positivo")

    def capture(self) -> None:
        if self.status == PaymentStatus.CAPTURED:
            return  # idempotente
        if self.status != PaymentStatus.PENDING:
            raise DomainError(f"Não é possível capturar pagamento em estado {self.status}")
        self.status = PaymentStatus.CAPTURED

    def fail(self, reason: str) -> None:
        if not reason:
            raise ValidationError("motivo obrigatório")
        if self.status == PaymentStatus.CAPTURED:
            raise DomainError("Pagamento capturado não pode falhar")
        if self.status == PaymentStatus.FAILED:
            return
        self.status = PaymentStatus.FAILED
