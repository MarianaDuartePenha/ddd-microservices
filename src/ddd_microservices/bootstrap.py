"""Composition root: conecta os dois bounded contexts via EventBus.

Em produção, cada contexto rodaria em processo próprio com um adaptador Kafka
implementando a porta EventBus. Aqui usamos InMemoryEventBus para demonstrar
o fluxo ponta a ponta.
"""

from __future__ import annotations

from dataclasses import dataclass

from ddd_microservices.orders.application.use_cases import ConfirmOrderUseCase, PlaceOrderUseCase
from ddd_microservices.orders.infrastructure.repository import InMemoryOrderRepository
from ddd_microservices.orders.interfaces import event_handlers as order_handlers
from ddd_microservices.payments.application.use_cases import (
    CapturePaymentUseCase,
    CreateAndCaptureChargeUseCase,
    CreateChargeUseCase,
)
from ddd_microservices.payments.infrastructure.repository import InMemoryPaymentRepository
from ddd_microservices.payments.interfaces import event_handlers as payment_handlers
from ddd_microservices.shared_kernel.in_memory_bus import InMemoryEventBus


@dataclass
class System:
    bus: InMemoryEventBus
    order_repo: InMemoryOrderRepository
    payment_repo: InMemoryPaymentRepository
    place_order: PlaceOrderUseCase
    confirm_order: ConfirmOrderUseCase
    create_charge: CreateChargeUseCase
    capture_payment: CapturePaymentUseCase


def build_system() -> System:
    bus = InMemoryEventBus()
    order_repo = InMemoryOrderRepository()
    payment_repo = InMemoryPaymentRepository()

    place_order = PlaceOrderUseCase(order_repo, bus)
    confirm_order = ConfirmOrderUseCase(order_repo, bus)
    create_charge = CreateChargeUseCase(payment_repo, bus)
    capture_payment = CapturePaymentUseCase(payment_repo, bus)
    create_and_capture = CreateAndCaptureChargeUseCase(payment_repo, bus)

    # Wiring: payments reage a OrderPlaced; orders reage a PaymentCaptured.
    payment_handlers.subscribe(bus, create_and_capture)
    order_handlers.subscribe(bus, confirm_order)

    return System(
        bus=bus,
        order_repo=order_repo,
        payment_repo=payment_repo,
        place_order=place_order,
        confirm_order=confirm_order,
        create_charge=create_charge,
        capture_payment=capture_payment,
    )
