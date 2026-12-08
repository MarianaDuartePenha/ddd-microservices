"""Implementação in-memory do EventBus (testes/local).

Em produção, substituir por adaptador Kafka (ver docs/ARCHITECTURE.md).
"""

from __future__ import annotations

from collections import defaultdict

from ddd_microservices.shared_kernel.events import DomainEvent, EventHandler


class InMemoryEventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self.published: list[DomainEvent] = []

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)
        for handler in list(self._handlers.get(event.event_type, [])):
            handler.handle(event)
