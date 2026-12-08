"""Entidades e regras do contexto de pedidos.

Este módulo NÃO importa nada do contexto de payments.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from ddd_microservices.shared_kernel.errors import DomainError, ValidationError
from ddd_microservices.shared_kernel.ids import CustomerId, OrderId
from ddd_microservices.shared_kernel.money import Money


class OrderStatus(StrEnum):
    PENDING_PAYMENT = "pending_payment"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price: Money

    def __post_init__(self) -> None:
        if not self.sku or len(self.sku) > 64:
            raise ValidationError("sku inválido")
        if self.quantity <= 0:
            raise ValidationError("quantity deve ser > 0")

    def total(self) -> Money:
        return Money(self.unit_price.amount_cents * self.quantity, self.unit_price.currency)


@dataclass(slots=True)
class Order:
    id: OrderId
    customer_id: CustomerId
    lines: list[OrderLine]
    status: OrderStatus = OrderStatus.PENDING_PAYMENT
    total: Money = field(default_factory=lambda: Money(0, "BRL"))
    payment_id: str | None = None

    def __post_init__(self) -> None:
        if not self.lines:
            raise ValidationError("Pedido precisa de ao menos um item")
        currency = self.lines[0].unit_price.currency
        if any(line.unit_price.currency != currency for line in self.lines):
            raise ValidationError("Todos os itens devem ter a mesma moeda")
        computed = Money(sum(line.total().amount_cents for line in self.lines), currency)
        if self.total.amount_cents == 0:
            self.total = computed
        if self.total != computed:
            raise ValidationError("Total do pedido inconsistente")

    def confirm(self, payment_id: str) -> None:
        if self.status == OrderStatus.CONFIRMED:
            if self.payment_id == payment_id:
                return  # idempotente
            raise DomainError("Pedido já confirmado por outro pagamento")
        if self.status != OrderStatus.PENDING_PAYMENT:
            raise DomainError(f"Não é possível confirmar pedido em estado {self.status}")
        if not payment_id:
            raise ValidationError("payment_id obrigatório")
        self.status = OrderStatus.CONFIRMED
        self.payment_id = payment_id

    def cancel(self) -> None:
        if self.status == OrderStatus.CONFIRMED:
            raise DomainError("Pedido confirmado não pode ser cancelado")
        if self.status == OrderStatus.CANCELLED:
            return
        self.status = OrderStatus.CANCELLED
