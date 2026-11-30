"""Regras do ADR 07: contratos, fronteiras públicas e grafo sem ciclos."""

import ast
from importlib.util import resolve_name
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "src"


def imports(path):
    package = "src." + ".".join(path.relative_to(SOURCE).parts[:-1])
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom):
            name = "." * node.level + (node.module or "")
            yield resolve_name(name, package) if node.level else name
        elif isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)


def test_cross_module_imports_use_public_contracts_only():
    violations = []
    for path in (SOURCE / "modules").rglob("*.py"):
        owner = path.relative_to(SOURCE).parts[1]
        for target in imports(path):
            parts = target.split(".")
            if (
                len(parts) >= 3
                and parts[:2] == ["src", "modules"]
                and parts[2] != owner
            ):
                if len(parts) != 4 or parts[3] not in {"public", "contracts"}:
                    violations.append((str(path), target))
    assert not violations, violations


def test_business_and_contracts_do_not_import_http_schemas_or_composition():
    violations = []
    for path in (SOURCE / "modules").rglob("*.py"):
        if path.name not in {
            "service.py",
            "clients.py",
            "adapters.py",
            "contracts.py",
            "public.py",
        }:
            continue
        for target in imports(path):
            if target.startswith(
                ("fastapi", "src.api", "src.application")
            ) or target.endswith((".schemas", ".router")):
                violations.append((str(path), target))
            if path.name == "contracts.py" and (
                target.startswith(("sqlalchemy", "geoalchemy2"))
                or target.endswith((".models", ".service"))
            ):
                violations.append((str(path), target))
    assert not violations, violations


def test_modules_have_no_dependency_cycles():
    graph = {}
    for path in (SOURCE / "modules").rglob("*.py"):
        owner = path.relative_to(SOURCE).parts[1]
        graph.setdefault(owner, set())
        for target in imports(path):
            parts = target.split(".")
            if (
                len(parts) >= 3
                and parts[:2] == ["src", "modules"]
                and parts[2] != owner
            ):
                graph[owner].add(parts[2])
    for owner in graph:
        pending = list(graph[owner])
        visited = set()
        while pending:
            other = pending.pop()
            assert other != owner, (owner, graph)
            if other not in visited:
                visited.add(other)
                pending.extend(graph.get(other, ()))


def test_foreign_models_are_restricted_to_explicit_read_model():
    allowed = SOURCE / "application" / "activity.py"
    violations = []
    for path in SOURCE.rglob("*.py"):
        parts = path.relative_to(SOURCE).parts
        owner = parts[1] if parts[0] == "modules" else None
        for target in imports(path):
            imported = target.split(".")
            if (
                len(imported) == 4
                and imported[:2] == ["src", "modules"]
                and imported[3] == "models"
            ):
                # Composition/read model and its two intentional table owners.
                if owner is None:
                    if path == allowed:
                        continue
                elif imported[2] == owner:
                    continue
                violations.append((str(path), target))
    assert not violations, violations


def test_http_schemas_only_import_application_contracts():
    violations = []
    for path in (SOURCE / "modules").glob("*/schemas.py"):
        for target in imports(path):
            if target.endswith((".service", ".models")):
                violations.append((str(path), target))
    assert not violations, violations


def test_aggregate_read_model_and_cleanup_helpers_do_not_commit():
    activity = SOURCE / "application" / "activity.py"
    for node in ast.walk(ast.parse(activity.read_text())):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"insert", "update", "delete"}
    for module in ["comments", "reports"]:
        path = SOURCE / "modules" / module / "public.py"
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                assert node.func.attr not in {"commit", "rollback"}, str(path)
