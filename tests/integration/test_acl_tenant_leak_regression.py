"""Regressão: falha de ACL não deve vazar dados entre clientes.

Incidente (ver docs/INCIDENT_RESPONSE.md): uma versão ingênua da ACL de
payments aceitava campos extras e propagava customer_id externo sem validar
vínculo com o pedido. O teste abaixo garante que a ACL só extrai o mínimo
necessário e que o fluxo não mistura dados de outro cliente.
"""

from __future__ import annotations

from ddd_microservices.bootstrap import build_system
from ddd_microservices.orders.application.commands import PlaceOrderCommand, PlaceOrderLine
from ddd_microservices.payments.application.acl import translate_order_placed
from ddd_microservices.shared_kernel.events import DomainEvent


def test_acl_ignores_foreign_customer_id_and_extra_pii() -> None:
    # Evento malicioso/adulterado: customer_id não bate com o pedido original.
    event = DomainEvent(
        event_type="orders.order_placed",
        aggregate_id="ord_1",
        payload={
            "order_id": "ord_1",
            "customer_id": "cus_ORIGINAL",
            "total_cents": 1000,
            "currency": "BRL",
            "customer_email": "vazado@exemplo.local",
            "cpf": "00000000000",
            "address": "Rua Secreta, 123",
            # tentativa de injetar outro cliente
            "billing_customer_id": "cus_INTRUSO",
        },
    )
    cmd = translate_order_placed(event)

    # A ACL deve manter apenas os campos do contrato mínimo.
    assert cmd.customer_id == "cus_ORIGINAL"
    assert cmd.order_id == "ord_1"
    assert not hasattr(cmd, "customer_email")
    assert not hasattr(cmd, "cpf")
    assert not hasattr(cmd, "address")
    assert not hasattr(cmd, "billing_customer_id")


def test_end_to_end_does_not_cross_customer_data_between_orders() -> None:
    system = build_system()

    system.place_order.execute(
        PlaceOrderCommand(
            order_id="ord_A",
            customer_id="cus_A",
            lines=[PlaceOrderLine(sku="SKU1", quantity=1, unit_price_cents=100, currency="BRL")],
        )
    )
    system.place_order.execute(
        PlaceOrderCommand(
            order_id="ord_B",
            customer_id="cus_B",
            lines=[PlaceOrderLine(sku="SKU2", quantity=1, unit_price_cents=200, currency="BRL")],
        )
    )

    pay_a = system.payment_repo.get_by_order_id("ord_A")
    pay_b = system.payment_repo.get_by_order_id("ord_B")
    assert pay_a is not None and pay_b is not None
    assert pay_a.customer_id.value == "cus_A"
    assert pay_b.customer_id.value == "cus_B"
    assert pay_a.order_id == "ord_A"
    assert pay_b.order_id == "ord_B"
