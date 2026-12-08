"""Definições de eventos do contexto de pedidos."""

from __future__ import annotations

from ddd_microservices.orders.domain.entities import Order
from ddd_microservices.shared_kernel.events import DomainEvent

ORDER_PLACED = "orders.order_placed"
ORDER_CONFIRMED = "orders.order_confirmed"


def order_placed_event(order: Order) -> DomainEvent:
    return DomainEvent(
        event_type=ORDER_PLACED,
        aggregate_id=order.id.value,
        payload={
            "order_id": order.id.value,
            "customer_id": order.customer_id.value,
            "total_cents": order.total.amount_cents,
            "currency": order.total.currency,
            "items": [
                {
                    "sku": line.sku,
                    "quantity": line.quantity,
                    "unit_price_cents": line.unit_price.amount_cents,
                }
                for line in order.lines
            ],
        },
    )


def order_confirmed_event(order: Order) -> DomainEvent:
    return DomainEvent(
        event_type=ORDER_CONFIRMED,
        aggregate_id=order.id.value,
        payload={
            "order_id": order.id.value,
            "payment_id": order.payment_id,
            "status": order.status.value,
        },
    )
