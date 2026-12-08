from __future__ import annotations

import pytest

from ddd_microservices.shared_kernel.money import Money


def test_money_add_same_currency() -> None:
    assert Money(100, "BRL").add(Money(250, "BRL")) == Money(350, "BRL")


def test_money_rejects_negative() -> None:
    with pytest.raises(ValueError):
        Money(-1, "BRL")


def test_money_rejects_float() -> None:
    with pytest.raises(TypeError):
        Money(10.5, "BRL")  # type: ignore[arg-type]


def test_money_rejects_currency_mismatch() -> None:
    with pytest.raises(ValueError):
        Money(100, "BRL").add(Money(100, "USD"))


def test_money_rejects_unknown_currency() -> None:
    with pytest.raises(ValueError):
        Money(100, "EUR")


def test_money_str() -> None:
    assert str(Money(1234, "BRL")) == "BRL 12.34"
