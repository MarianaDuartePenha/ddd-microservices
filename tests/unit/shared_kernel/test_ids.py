from __future__ import annotations

import pytest

from ddd_microservices.shared_kernel.ids import CustomerId, OrderId, PaymentId, new_id


def test_new_id_has_prefix() -> None:
    value = new_id("ord")
    assert value.startswith("ord_")
    assert len(value) > 10


def test_order_id_rejects_empty() -> None:
    with pytest.raises(ValueError):
        OrderId("")


def test_order_id_rejects_too_long() -> None:
    with pytest.raises(ValueError):
        OrderId("x" * 65)


def test_payment_id_str() -> None:
    assert str(PaymentId("pay_1")) == "pay_1"


def test_customer_id_valid() -> None:
    assert CustomerId("cus_1").value == "cus_1"
