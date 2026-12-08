"""App FastAPI do contexto de pagamentos."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from ddd_microservices.payments.application.commands import (
    CapturePaymentCommand,
    CreateChargeCommand,
)
from ddd_microservices.payments.application.use_cases import (
    CapturePaymentUseCase,
    CreateChargeUseCase,
)
from ddd_microservices.payments.domain.entities import Payment
from ddd_microservices.payments.infrastructure.repository import InMemoryPaymentRepository
from ddd_microservices.payments.interfaces.schemas import CreateChargeRequest, PaymentResponse
from ddd_microservices.shared_kernel.errors import DomainError, NotFoundError
from ddd_microservices.shared_kernel.in_memory_bus import InMemoryEventBus


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    message: str


def _to_response(payment: Payment) -> PaymentResponse:
    return PaymentResponse(
        payment_id=payment.id.value,
        order_id=payment.order_id,
        customer_id=payment.customer_id.value,
        amount_cents=payment.amount.amount_cents,
        currency=payment.amount.currency,
        status=payment.status.value,
    )


def create_app(
    repository: InMemoryPaymentRepository | None = None,
    bus: InMemoryEventBus | None = None,
) -> FastAPI:
    repo = repository or InMemoryPaymentRepository()
    event_bus = bus or InMemoryEventBus()
    create_charge_uc = CreateChargeUseCase(repo, event_bus)
    capture_payment_uc = CapturePaymentUseCase(repo, event_bus)

    app = FastAPI(title="loja_01 - Payments", version="0.1.0")
    app.state.repository = repo
    app.state.bus = event_bus

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "payments"}

    @app.post("/charges", response_model=PaymentResponse, status_code=201)
    def create_charge(body: CreateChargeRequest) -> PaymentResponse:
        try:
            payment = create_charge_uc.execute(
                CreateChargeCommand(
                    payment_id=body.payment_id,
                    order_id=body.order_id,
                    customer_id=body.customer_id,
                    amount_cents=body.amount_cents,
                    currency=body.currency,
                )
            )
        except DomainError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _to_response(payment)

    @app.post("/charges/{payment_id}/capture", response_model=PaymentResponse)
    def capture(payment_id: str) -> PaymentResponse:
        try:
            payment = capture_payment_uc.execute(CapturePaymentCommand(payment_id=payment_id))
        except NotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except DomainError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _to_response(payment)

    @app.get("/charges/{payment_id}", response_model=PaymentResponse)
    def get_charge(payment_id: str) -> PaymentResponse:
        payment = repo.get_by_id_str(payment_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Pagamento não encontrado")
        return _to_response(payment)

    return app


app = create_app()
