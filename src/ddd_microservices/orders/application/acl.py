"""Anti-corruption layer: traduz eventos externos para comandos do contexto orders.

Este módulo é a ÚNICA fronteira que conhece o formato de eventos de payments.
Ele NÃO importa o domínio de payments.
"""

from __future__ import annotations

from dataclasses import dataclass

from ddd_microservices.orders.application.commands import ConfirmOrderCommand
from ddd_microservices.shared_kernel.errors import ValidationError
from ddd_microservices.shared_kernel.events import DomainEvent

PAYMENT_CAPTURED_EVENT = "payments.payment_captured"


@dataclass(frozen=True, slots=True)
class PaymentCapturedView:
    """Modelo interno (orders) derivado de evento externo."""

    order_id: str
    payment_id: str
    status: str


def translate_payment_captured(event: DomainEvent) -> ConfirmOrderCommand:
    """Traduz evento externo de pagamento para comando local.

    Rejeita payloads inválidos ou incompletos para evitar vazamento de dados
    malformados entre contextos.
    """
    if event.event_type != PAYMENT_CAPTURED_EVENT:
        raise ValidationError(f"Evento inesperado: {event.event_type}")
    payload = event.payload
    order_id = _required_str(payload, "order_id")
    payment_id = _required_str(payload, "payment_id")
    status = _required_str(payload, "status")
    if status != "captured":
        raise ValidationError("Somente pagamentos capturados confirmam pedido")
    # O campo customer_id, se vier, é deliberadamente ignorado: orders não confia
    # em dados de cliente vindos do contexto de payments para evitar vazamento.
    return ConfirmOrderCommand(order_id=order_id, payment_id=payment_id)


def _required_str(payload: dict[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"Campo obrigatório ausente/inválido: {key}")
    return value
