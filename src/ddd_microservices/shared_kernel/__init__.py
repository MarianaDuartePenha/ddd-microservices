"""Kernel compartilhado: apenas tipos genéricos sem regra de domínio de contexto."""

from ddd_microservices.shared_kernel.errors import DomainError, NotFoundError, ValidationError
from ddd_microservices.shared_kernel.events import DomainEvent, EventBus
from ddd_microservices.shared_kernel.ids import CustomerId, OrderId, PaymentId, new_id
from ddd_microservices.shared_kernel.money import Money

__all__ = [
    "CustomerId",
    "DomainError",
    "DomainEvent",
    "EventBus",
    "Money",
    "NotFoundError",
    "OrderId",
    "PaymentId",
    "ValidationError",
    "new_id",
]
