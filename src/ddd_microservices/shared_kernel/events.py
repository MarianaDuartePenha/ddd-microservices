"""Contrato de eventos de domínio e porta de barramento.

O barramento transporta eventos genéricos (payload dict). Cada contexto
traduz payloads externos via ACL, evitando acoplamento de domínio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import uuid4


def _utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class DomainEvent:
    event_type: str
    aggregate_id: str
    payload: dict[str, Any]
    event_id: str = field(default_factory=lambda: uuid4().hex)
    occurred_at: datetime = field(default_factory=_utcnow)
    schema_version: int = 1

    def __post_init__(self) -> None:
        if not self.event_type:
            raise ValueError("event_type obrigatório")
        if not self.aggregate_id:
            raise ValueError("aggregate_id obrigatório")


class EventHandler(Protocol):
    def handle(self, event: DomainEvent) -> None: ...


class EventBus(Protocol):
    """Porta de publicação/assinatura de eventos."""

    def publish(self, event: DomainEvent) -> None: ...

    def subscribe(self, event_type: str, handler: EventHandler) -> None: ...
