"""Schemas Pydantic da borda HTTP (payments)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CreateChargeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_id: str = Field(min_length=1, max_length=64)
    order_id: str = Field(min_length=1, max_length=64)
    customer_id: str = Field(min_length=1, max_length=64)
    amount_cents: int = Field(gt=0, le=100_000_000)
    currency: str = Field(default="BRL", pattern="^(BRL|USD)$")


class PaymentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_id: str
    order_id: str
    customer_id: str
    amount_cents: int
    currency: str
    status: str
