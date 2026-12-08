"""Schemas Pydantic da borda HTTP (orders)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class OrderLineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1, max_length=64)
    quantity: int = Field(ge=1, le=10_000)
    unit_price_cents: int = Field(ge=0, le=100_000_000)
    currency: str = Field(default="BRL", pattern="^(BRL|USD)$")


class PlaceOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(min_length=1, max_length=64)
    customer_id: str = Field(min_length=1, max_length=64)
    lines: list[OrderLineIn] = Field(min_length=1, max_length=100)


class OrderResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str
    customer_id: str
    status: str
    total_cents: int
    currency: str
    payment_id: str | None = None
