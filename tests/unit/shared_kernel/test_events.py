from __future__ import annotations

import pytest

from ddd_microservices.shared_kernel.events import DomainEvent


def test_domain_event_requires_type() -> None:
    with pytest.raises(ValueError):
        DomainEvent(event_type="", aggregate_id="a", payload={})


def test_domain_event_requires_aggregate() -> None:
    with pytest.raises(ValueError):
        DomainEvent(event_type="x.y", aggregate_id="", payload={})


def test_domain_event_defaults() -> None:
    e = DomainEvent(event_type="x.y", aggregate_id="a", payload={"k": 1})
    assert e.schema_version == 1
    assert e.event_id
    assert e.occurred_at.tzinfo is not None
