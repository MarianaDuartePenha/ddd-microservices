"""Casos de uso: criar pedido e confirmar pedido a partir de pagamento."""

from __future__ import annotations

from ddd_microservices.orders.application.commands import ConfirmOrderCommand, PlaceOrderCommand
from ddd_microservices.orders.application.ports import OrderRepository
from ddd_microservices.orders.domain.entities import Order, OrderLine
from ddd_microservices.orders.domain.events import order_confirmed_event, order_placed_event
from ddd_microservices.shared_kernel.errors import ConflictError, NotFoundError
from ddd_microservices.shared_kernel.events import EventBus
from ddd_microservices.shared_kernel.ids import CustomerId, OrderId
from ddd_microservices.shared_kernel.money import Money


class PlaceOrderUseCase:
    def __init__(self, repository: OrderRepository, bus: EventBus) -> None:
        self._repository = repository
        self._bus = bus

    def execute(self, cmd: PlaceOrderCommand) -> Order:
        existing = self._repository.get_by_id_str(cmd.order_id)
        if existing is not None:
            raise ConflictError(f"Pedido {cmd.order_id} já existe")
        order = Order(
            id=OrderId(cmd.order_id),
            customer_id=CustomerId(cmd.customer_id),
            lines=[
                OrderLine(
                    sku=line.sku,
                    quantity=line.quantity,
                    unit_price=Money(line.unit_price_cents, line.currency),
                )
                for line in cmd.lines
            ],
        )
        self._repository.save(order)
        self._bus.publish(order_placed_event(order))
        return order


class ConfirmOrderUseCase:
    def __init__(self, repository: OrderRepository, bus: EventBus) -> None:
        self._repository = repository
        self._bus = bus

    def execute(self, cmd: ConfirmOrderCommand) -> Order:
        order = self._repository.get_by_id_str(cmd.order_id)
        if order is None:
            raise NotFoundError(f"Pedido {cmd.order_id} não encontrado")
        order.confirm(payment_id=cmd.payment_id)
        self._repository.save(order)
        self._bus.publish(order_confirmed_event(order))
        return order
