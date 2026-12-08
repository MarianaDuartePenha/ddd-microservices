"""Consumers de eventos externos (orders).

Usa ACL para traduzir eventos de payments antes de chamar o caso de uso.
"""
from __future__ import annotations

from ddd_microservices.orders.application.acl import (
    PAYMENT_CAPTURED_EVENT,
    translate_payment_captured,
)
from ddd_microservices.orders.application.use_cases import ConfirmOrderUseCase
from ddd_microservices.shared_kernel.events import DomainEvent


class PaymentCapturedHandler:
    def __init__(self, use_case: ConfirmOrderUseCase) -> None:
        self._use_case = use_case

    def handle(self, event: DomainEvent) -> None:
        cmd = translate_payment_captured(event)
        self._use_case.execute(cmd)


def subscribe(bus: object, use_case: ConfirmOrderUseCase) -> None:
    subscribe_fn = bus.subscribe
    subscribe_fn(PAYMENT_CAPTURED_EVENT, PaymentCapturedHandler(use_case))
