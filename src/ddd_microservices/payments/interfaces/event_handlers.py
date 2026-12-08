"""Consumers de eventos externos (payments).

Usa ACL para traduzir eventos de orders antes de chamar o caso de uso.
"""
from __future__ import annotations

from ddd_microservices.payments.application.acl import ORDER_PLACED_EVENT, translate_order_placed
from ddd_microservices.payments.application.use_cases import CreateAndCaptureChargeUseCase
from ddd_microservices.shared_kernel.events import DomainEvent


class OrderPlacedHandler:
    def __init__(self, use_case: CreateAndCaptureChargeUseCase) -> None:
        self._use_case = use_case

    def handle(self, event: DomainEvent) -> None:
        cmd = translate_order_placed(event)
        self._use_case.execute(cmd)


def subscribe(bus: object, use_case: CreateAndCaptureChargeUseCase) -> None:
    """Registra handlers no bus (duck-typed para evitar acoplamento ao in-memory)."""
    subscribe_fn = bus.subscribe
    subscribe_fn(ORDER_PLACED_EVENT, OrderPlacedHandler(use_case))
