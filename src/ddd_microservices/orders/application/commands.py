"""Comandos de entrada do contexto de pedidos."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlaceOrderLine:
    sku: str
    quantity: int
    unit_price_cents: int
    currency: str = "BRL"


@dataclass(frozen=True, slots=True)
class PlaceOrderCommand:
    order_id: str
    customer_id: str
    lines: list[PlaceOrderLine]


@dataclass(frozen=True, slots=True)
class ConfirmOrderCommand:
    order_id: str
    payment_id: str
