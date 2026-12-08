from __future__ import annotations

from ddd_microservices.bootstrap import build_system
from ddd_microservices.orders.application.commands import PlaceOrderCommand, PlaceOrderLine


def test_order_to_payment_to_confirmation_flow() -> None:
    system = build_system()

    order = system.place_order.execute(
        PlaceOrderCommand(
            order_id="ord_100",
            customer_id="cus_100",
            lines=[PlaceOrderLine(sku="SKU-9", quantity=2, unit_price_cents=500, currency="BRL")],
        )
    )
    # O retorno vem do caso de uso de criação; como o bus in-memory é síncrono,
    # os handlers já rodaram (pagamento capturado + pedido confirmado).
    assert order.id.value == "ord_100"

    saved_order = system.order_repo.get_by_id_str("ord_100")
    assert saved_order is not None
    assert saved_order.status.value == "confirmed"
    assert saved_order.payment_id is not None

    payment = system.payment_repo.get_by_order_id("ord_100")
    assert payment is not None
    assert payment.status.value == "captured"
    assert payment.amount.amount_cents == 1000

    event_types = [e.event_type for e in system.bus.published]
    assert event_types == [
        "orders.order_placed",
        "payments.payment_captured",
        "orders.order_confirmed",
    ]
