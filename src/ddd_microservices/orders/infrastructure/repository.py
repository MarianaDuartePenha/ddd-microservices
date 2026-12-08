"""Repositório in-memory de pedidos."""

from __future__ import annotations

from ddd_microservices.orders.domain.entities import Order
from ddd_microservices.shared_kernel.ids import OrderId


class InMemoryOrderRepository:
    def __init__(self) -> None:
        self._items: dict[str, Order] = {}

    def save(self, order: Order) -> None:
        self._items[order.id.value] = order

    def get(self, order_id: OrderId) -> Order | None:
        return self._items.get(order_id.value)

    def get_by_id_str(self, order_id: str) -> Order | None:
        return self._items.get(order_id)

    def list_all(self) -> list[Order]:
        return list(self._items.values())
