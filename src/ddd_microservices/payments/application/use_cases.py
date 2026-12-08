"""Casos de uso: criar cobrança e capturar pagamento."""

from __future__ import annotations

from ddd_microservices.payments.application.commands import (
    CapturePaymentCommand,
    CreateChargeCommand,
)
from ddd_microservices.payments.application.ports import PaymentRepository
from ddd_microservices.payments.domain.entities import Payment
from ddd_microservices.payments.domain.events import payment_captured_event
from ddd_microservices.shared_kernel.errors import NotFoundError
from ddd_microservices.shared_kernel.events import EventBus
from ddd_microservices.shared_kernel.ids import CustomerId, PaymentId
from ddd_microservices.shared_kernel.money import Money


class CreateChargeUseCase:
    def __init__(self, repository: PaymentRepository, bus: EventBus) -> None:
        self._repository = repository
        self._bus = bus

    def execute(self, cmd: CreateChargeCommand) -> Payment:
        existing = self._repository.get_by_order_id(cmd.order_id)
        if existing is not None:
            # Idempotência: o mesmo pedido não gera duas cobranças.
            return existing
        payment = Payment(
            id=PaymentId(cmd.payment_id),
            order_id=cmd.order_id,
            customer_id=CustomerId(cmd.customer_id),
            amount=Money(cmd.amount_cents, cmd.currency),
        )
        self._repository.save(payment)
        return payment


class CapturePaymentUseCase:
    def __init__(self, repository: PaymentRepository, bus: EventBus) -> None:
        self._repository = repository
        self._bus = bus

    def execute(self, cmd: CapturePaymentCommand) -> Payment:
        payment = self._repository.get_by_id_str(cmd.payment_id)
        if payment is None:
            raise NotFoundError(f"Pagamento {cmd.payment_id} não encontrado")
        payment.capture()
        self._repository.save(payment)
        self._bus.publish(payment_captured_event(payment))
        return payment


class CreateAndCaptureChargeUseCase:
    """Fluxo usado pelo consumidor de evento OrderPlaced."""

    def __init__(self, repository: PaymentRepository, bus: EventBus) -> None:
        self._create = CreateChargeUseCase(repository, bus)
        self._capture = CapturePaymentUseCase(repository, bus)
        self._repository = repository

    def execute(self, cmd: CreateChargeCommand) -> Payment:
        payment = self._create.execute(cmd)
        if payment.status.value == "captured":
            return payment
        return self._capture.execute(CapturePaymentCommand(payment_id=payment.id.value))
