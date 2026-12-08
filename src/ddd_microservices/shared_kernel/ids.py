"""Identificadores tipados compartilhados.

IDs são strings opacas validadas na borda; o domínio não depende de banco.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4


def _validate(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} não pode ser vazio")
    if len(value) > 64:
        raise ValueError(f"{name} excede tamanho máximo")
    return value.strip()


def new_id(prefix: str) -> str:
    """Gera um identificador opaco com prefixo legível (sem PII)."""
    return f"{prefix}_{uuid4().hex}"


@dataclass(frozen=True, slots=True)
class OrderId:
    value: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _validate(self.value, "OrderId"))

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class PaymentId:
    value: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _validate(self.value, "PaymentId"))

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class CustomerId:
    value: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _validate(self.value, "CustomerId"))

    def __str__(self) -> str:
        return self.value
