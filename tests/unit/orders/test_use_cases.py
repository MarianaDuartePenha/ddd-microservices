from __future__ import annotations

import pytest

from ddd_microservices.orders.application.commands import (
    ConfirmOrderCommand,
    PlaceOrderCommand,
    PlaceOrderLine,
)
from ddd_microservices.orders.application.use_cases import ConfirmOrderUseCase, PlaceOrderUseCase
from ddd_microservices.orders.infrastructure.repository import InMemoryOrderRepository
from ddd_microservices.shared_kernel.errors import ConflictError, NotFoundError
from ddd_microservices.shared_kernel.in_memory_bus import InMemoryEventBus


def _cmd(order_id: str = "ord_1") -> PlaceOrderCommand:
    return PlaceOrderCommand(
        order_id=order_id,
        customer_id="cus_1",
        lines=[PlaceOrderLine(sku="SKU-1", quantity=1, unit_price_cents=1500, currency="BRL")],
    )


def test_place_order_publishes_event() -> None:
    bus = InMemoryEventBus()
    uc = PlaceOrderUseCase(InMemoryOrderRepository(), bus)
    order = uc.execute(_cmd())
    assert order.id.value == "ord_1"
    assert len(bus.published) == 1
    assert bus.published[0].event_type == "orders.order_placed"


def test_place_order_rejects_duplicate() -> None:
    repo = InMemoryOrderRepository()
    bus = InMemoryEventBus()
    uc = PlaceOrderUseCase(repo, bus)
    uc.execute(_cmd())
    with pytest.raises(ConflictError):
        uc.execute(_cmd())


def test_confirm_order_not_found() -> None:
    uc = ConfirmOrderUseCase(InMemoryOrderRepository(), InMemoryEventBus())
    with pytest.raises(NotFoundError):
        uc.execute(ConfirmOrderCommand(order_id="missing", payment_id="pay_1"))
