"""App FastAPI do contexto de pedidos."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from ddd_microservices.orders.application.commands import PlaceOrderCommand, PlaceOrderLine
from ddd_microservices.orders.application.use_cases import PlaceOrderUseCase
from ddd_microservices.orders.domain.entities import Order
from ddd_microservices.orders.infrastructure.repository import InMemoryOrderRepository
from ddd_microservices.orders.interfaces.schemas import OrderResponse, PlaceOrderRequest
from ddd_microservices.shared_kernel.errors import ConflictError, DomainError
from ddd_microservices.shared_kernel.in_memory_bus import InMemoryEventBus


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    message: str


def _to_response(order: Order) -> OrderResponse:
    return OrderResponse(
        order_id=order.id.value,
        customer_id=order.customer_id.value,
        status=order.status.value,
        total_cents=order.total.amount_cents,
        currency=order.total.currency,
        payment_id=order.payment_id,
    )


def create_app(
    repository: InMemoryOrderRepository | None = None,
    bus: InMemoryEventBus | None = None,
) -> FastAPI:
    repo = repository or InMemoryOrderRepository()
    event_bus = bus or InMemoryEventBus()
    place_order = PlaceOrderUseCase(repo, event_bus)

    app = FastAPI(title="loja_01 - Orders", version="0.1.0")
    app.state.repository = repo
    app.state.bus = event_bus

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "orders"}

    @app.post(
        "/orders",
        response_model=OrderResponse,
        status_code=201,
        responses={409: {"model": ErrorResponse}},
    )
    def create_order(body: PlaceOrderRequest) -> OrderResponse:
        cmd = PlaceOrderCommand(
            order_id=body.order_id,
            customer_id=body.customer_id,
            lines=[
                PlaceOrderLine(
                    sku=line.sku,
                    quantity=line.quantity,
                    unit_price_cents=line.unit_price_cents,
                    currency=line.currency,
                )
                for line in body.lines
            ],
        )
        try:
            order = place_order.execute(cmd)
        except ConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except DomainError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _to_response(order)

    @app.get(
        "/orders/{order_id}",
        response_model=OrderResponse,
        responses={404: {"model": ErrorResponse}},
    )
    def get_order(order_id: str) -> OrderResponse:
        order = repo.get_by_id_str(order_id)
        if order is None:
            raise HTTPException(status_code=404, detail="Pedido não encontrado")
        return _to_response(order)

    return app


app = create_app()
