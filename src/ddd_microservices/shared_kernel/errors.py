"""Erros base compartilhados (sem detalhes de infraestrutura)."""

from __future__ import annotations


class DomainError(Exception):
    """Erro de regra de negócio."""


class ValidationError(DomainError):
    """Entrada inválida na borda/domínio."""


class NotFoundError(DomainError):
    """Agregado não encontrado."""


class ConflictError(DomainError):
    """Conflito de estado (duplicidade/idempotência)."""
