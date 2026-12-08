"""Anti-corruption layer: traduz OrderPlaced (externo) para comando local.

Não importa o domínio de orders. Apenas conhece o CONTRATO do evento.
"""

from __future__ import annotations

from ddd_microservices.payments.application.commands import CreateChargeCommand
from ddd_microservices.shared_kernel.errors import ValidationError
from ddd_microservices.shared_kernel.events import DomainEvent
from ddd_microservices.shared_kernel.ids import new_id

ORDER_PLACED_EVENT = "orders.order_placed"


def translate_order_placed(event: DomainEvent) -> CreateChargeCommand:
    if event.event_type != ORDER_PLACED_EVENT:
        raise ValidationError(f"Evento inesperado: {event.event_type}")
    payload = event.payload
    order_id = _required_str(payload, "order_id")
    customer_id = _required_str(payload, "customer_id")
    amount_cents = _required_int(payload, "total_cents")
    currency = _required_str(payload, "currency")
    # Campos extras do pedido (items, endereço, etc.) são ignorados deliberadamente.
    # O contexto de payments só recebe o mínimo necessário para cobrança.
    return CreateChargeCommand(
        payment_id=new_id("pay"),
        order_id=order_id,
        customer_id=customer_id,
        amount_cents=amount_cents,
        currency=currency,
    )


def _required_str(payload: dict[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"Campo obrigatório ausente/inválido: {key}")
    return value


def _required_int(payload: dict[str, object], key: str) -> int:
    value = payload.get(key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError(f"Campo obrigatório ausente/inválido: {key}")
    return value
