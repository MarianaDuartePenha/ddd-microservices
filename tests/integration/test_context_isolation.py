"""Garante isolamento entre bounded contexts.

O domínio de orders não deve importar payments (e vice-versa) em nível de código.
A integração acontece apenas por eventos/ACL.
"""

from __future__ import annotations

import ast
from pathlib import Path


def _imports_of_tree(root: Path) -> list[str]:
    imports: list[str] = []
    for py_file in root.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
    return imports


def test_orders_context_does_not_import_payments() -> None:
    src = Path(__file__).resolve().parents[2] / "src" / "ddd_microservices" / "orders"
    imports = _imports_of_tree(src)
    offenders = [i for i in imports if "payments" in i]
    assert offenders == [], f"orders importa payments: {offenders}"


def test_payments_context_does_not_import_orders() -> None:
    src = Path(__file__).resolve().parents[2] / "src" / "ddd_microservices" / "payments"
    imports = _imports_of_tree(src)
    offenders = [i for i in imports if "orders" in i]
    assert offenders == [], f"payments importa orders: {offenders}"


def test_shared_kernel_does_not_import_contexts() -> None:
    src = Path(__file__).resolve().parents[2] / "src" / "ddd_microservices" / "shared_kernel"
    imports = _imports_of_tree(src)
    offenders = [i for i in imports if "orders" in i or "payments" in i]
    assert offenders == [], f"shared_kernel importa contextos: {offenders}"
