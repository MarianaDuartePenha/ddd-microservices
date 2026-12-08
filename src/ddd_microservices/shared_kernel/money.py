"""Value object Money: valor monetário inteiro (centavos) para evitar float."""

from __future__ import annotations

from dataclasses import dataclass

_ALLOWED_CURRENCIES = {"BRL", "USD"}


@dataclass(frozen=True, slots=True)
class Money:
    amount_cents: int
    currency: str = "BRL"

    def __post_init__(self) -> None:
        if not isinstance(self.amount_cents, int):
            raise TypeError("amount_cents deve ser int")
        if self.amount_cents < 0:
            raise ValueError("amount_cents não pode ser negativo")
        if self.currency not in _ALLOWED_CURRENCIES:
            raise ValueError(f"Moeda não suportada: {self.currency}")

    def add(self, other: Money) -> Money:
        self._assert_same_currency(other)
        return Money(self.amount_cents + other.amount_cents, self.currency)

    def _assert_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise ValueError("Moedas diferentes não podem ser somadas")

    def __str__(self) -> str:
        whole = self.amount_cents // 100
        frac = self.amount_cents % 100
        return f"{self.currency} {whole}.{frac:02d}"
