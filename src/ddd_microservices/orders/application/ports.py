"""Portas do contexto de pedidos."""

from __future__ import annotations

from typing import Protocol

from ddd_microservices.orders.domain.entities import Order
from ddd_microservices.shared_kernel.ids import OrderId


class OrderRepository(Protocol):
    def save(self, order: Order) -> None: ...

    def get(self, order_id: OrderId) -> Order | None: ...

    def get_by_id_str(self, order_id: str) -> Order | None: ...
