"""Comandos do contexto de pagamentos."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CreateChargeCommand:
    payment_id: str
    order_id: str
    customer_id: str
    amount_cents: int
    currency: str


@dataclass(frozen=True, slots=True)
class CapturePaymentCommand:
    payment_id: str
