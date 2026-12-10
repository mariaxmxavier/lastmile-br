"""Offline architecture fitness checks for the courier modular monolith."""

from __future__ import annotations

import ast
from pathlib import Path
import re
from typing import Any

import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
ADL_PATH = REPOSITORY_ROOT / "openspec" / "courier-runtime.adl.yaml"
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


def _load_adl() -> dict[str, Any]:
    return yaml.safe_load(ADL_PATH.read_text(encoding="utf-8"))


def _repository_path(relative_path: str) -> Path:
    return REPOSITORY_ROOT / relative_path


def _source_files(root: Path) -> list[Path]:
    if root.is_file() and root.suffix == ".py":
        return [root]
    if not root.is_dir():
        return []
    return sorted(
        path
        for path in root.rglob("*.py")
        if "__pycache__" not in path.parts and "tests" not in path.parts
    )


def _component_for_import(import_name: str, components: dict[str, Any]) -> str | None:
    package_owners = {
        package_name: component_name
        for component_name, component in components.items()
        for package_name in component["package_names"]
    }
    matches = [
        (package_name, owner)
        for package_name, owner in package_owners.items()
        if import_name == package_name or import_name.startswith(package_name + ".")
    ]
    return max(matches, key=lambda match: len(match[0]))[1] if matches else None


def _package_for_source(source_file: Path, component: dict[str, Any]) -> str | None:
    for source_package in component.get("source_packages", []):
        root = Path(source_package["path"])
        if not root.is_absolute():
            root = REPOSITORY_ROOT / root
        try:
            relative = source_file.relative_to(root)
        except ValueError:
            continue
        package_parts = source_package["package"].split(".")
        package_parts.extend(relative.parent.parts)
        return ".".join(package_parts)
    return None


def _imports(
    tree: ast.Module, source_file: Path, component: dict[str, Any]
) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    package = _package_for_source(source_file, component)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module:
                    found.append((node.lineno, node.module))
                continue
            if package is None:
                found.append((node.lineno, "__unresolved_relative_import__"))
                continue
            package_parts = package.split(".")
            parents_to_remove = node.level - 1
            if parents_to_remove >= len(package_parts):
                found.append((node.lineno, "__unresolved_relative_import__"))
                continue
            target_parts = package_parts[: len(package_parts) - parents_to_remove]
            if node.module:
                target_parts.extend(node.module.split("."))
                found.append((node.lineno, ".".join(target_parts)))
            else:
                found.extend(
                    (node.lineno, ".".join([*target_parts, alias.name]))
                    for alias in node.names
                    if alias.name != "*"
                )
    return found


def _dependency_violations(
    component_name: str,
    source_files: list[Path],
    components: dict[str, Any],
    relative_to: Path = REPOSITORY_ROOT,
) -> list[str]:
    allowed = set(components[component_name]["outbound_dependencies"])
    violations: list[str] = []
    for source_file in source_files:
        tree = ast.parse(
            source_file.read_text(encoding="utf-8"), filename=str(source_file)
        )
        for line_number, imported in _imports(
            tree, source_file, components[component_name]
        ):
            if imported == "__unresolved_relative_import__":
                violations.append(
                    f"{source_file.relative_to(relative_to)}:{line_number} "
                    f"{component_name} has an unresolved relative import"
                )
                continue
            imported_component = _component_for_import(imported, components)
            if (
                imported_component is not None
                and imported_component != component_name
                and imported_component not in allowed
            ):
                violations.append(
                    f"{source_file.relative_to(relative_to)}:{line_number} "
                    f"{component_name} imports {imported_component} ({imported})"
                )
    return violations


def _store_violations(
    components: dict[str, Any],
    stores: list[dict[str, Any]],
    relative_to: Path = REPOSITORY_ROOT,
) -> list[str]:
    filename_owner = {store["filename"]: store["owner"] for store in stores}
    roots_by_owner = {
        component_name: [_repository_path(root) for root in component["source_roots"]]
        for component_name, component in components.items()
    }
    violations: list[str] = []
    for component_name, roots in roots_by_owner.items():
        for root in roots:
            for source_file in _source_files(root):
                tree = ast.parse(
                    source_file.read_text(encoding="utf-8"), filename=str(source_file)
                )
                for node in ast.walk(tree):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        owner = filename_owner.get(node.value)
                        if owner is not None and owner != component_name:
                            violations.append(
                                f"{source_file.relative_to(relative_to)}:"
                                f"{node.lineno} {node.value} belongs to {owner}, "
                                f"not {component_name}"
                            )
    return violations


def _decorated_routes(source_files: list[Path]) -> set[tuple[str, str]]:
    routes: set[tuple[str, str]] = set()
    for source_file in source_files:
        tree = ast.parse(
            source_file.read_text(encoding="utf-8"), filename=str(source_file)
        )
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(
                    decorator.func, ast.Attribute
                ):
                    continue
                method = decorator.func.attr.lower()
                if (
                    isinstance(decorator.func.value, ast.Name)
                    and decorator.func.value.id == "router"
                    and method in HTTP_METHODS
                    and decorator.args
                    and isinstance(decorator.args[0], ast.Constant)
                    and isinstance(decorator.args[0].value, str)
                ):
                    routes.add((method.upper(), decorator.args[0].value))
    return routes


def _contract_routes(contract_path: Path) -> set[tuple[str, str]]:
    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    return {
        (method.upper(), path)
        for path, operations in contract["paths"].items()
        for method in operations
        if method.lower() in HTTP_METHODS
    }


def _normalize_path(path: str) -> str:
    return re.sub(r"\{[^{}]+\}", "{}", path)


def test_declared_source_roots_and_contracts_exist() -> None:
    """Require every source, router, contract, and composition path in the ADL."""
    adl = _load_adl()
    declared = [deployable["source"] for deployable in adl["runtime"]["deployables"]]
    declared.append(adl["composition_root"]["source"])
    declared.extend(
        source_root
        for component in adl["components"].values()
        for source_root in component["source_roots"]
    )
    declared.extend(
        source_package["path"]
        for component in adl["components"].values()
        for source_package in component["source_packages"]
    )
    declared.extend(contract["path"] for contract in adl["http_contracts"].values())
    declared.extend(
        router
        for contract in adl["http_contracts"].values()
        for router in contract["routers"]
    )
    declared.extend(store["schema"] for store in adl["stores"] if "schema" in store)

    missing = [path for path in declared if not _repository_path(path).exists()]

    assert not missing, f"ADL declares paths that do not exist: {missing}"


def test_current_import_edges_pass_and_cross_module_fixture_fails(
    tmp_path: Path,
) -> None:
    """Allow ADL import edges and identify an introduced cross-module edge.

    Args:
        tmp_path: Isolated location for the prohibited import fixture.
    """
    adl = _load_adl()
    components = adl["components"]
    violations = [
        violation
        for component_name, component in components.items()
        for source_root in component["source_roots"]
        for violation in _dependency_violations(
            component_name,
            _source_files(_repository_path(source_root)),
            components,
        )
    ]
    assert violations == []

    fixture = tmp_path / "delivery" / "domain" / "violating.py"
    fixture.parent.mkdir(parents=True)
    fixture.write_text("from assistant.domain import conversation\n", encoding="utf-8")
    fixture_violations = _dependency_violations(
        "delivery", [fixture], components, relative_to=tmp_path
    )

    assert len(fixture_violations) == 1
    assert "delivery imports assistant" in fixture_violations[0]

    relative_fixture = tmp_path / "relative" / "bad_import.py"
    relative_fixture.parent.mkdir()
    relative_fixture.write_text("from .. import assistant\n", encoding="utf-8")
    relative_delivery = {
        **components["delivery"],
        "source_packages": [
            {"path": str(relative_fixture.parent), "package": "services.delivery"}
        ],
    }
    relative_components = {**components, "delivery": relative_delivery}
    relative_violations = _dependency_violations(
        "delivery", [relative_fixture], relative_components, relative_to=tmp_path
    )

    assert len(relative_violations) == 1
    assert "delivery imports assistant" in relative_violations[0]

    shared_fixture = tmp_path / "shared" / "bad_import.py"
    shared_fixture.parent.mkdir()
    shared_fixture.write_text("from delivery.domain import models\n", encoding="utf-8")
    shared_violations = _dependency_violations(
        "shared", [shared_fixture], components, relative_to=tmp_path
    )

    assert len(shared_violations) == 1
    assert "shared imports delivery" in shared_violations[0]


def test_current_store_ownership_passes_and_foreign_store_fixture_fails(
    tmp_path: Path,
) -> None:
    """Keep runtime store filenames within their declared module owner.

    Args:
        tmp_path: Isolated location for the prohibited foreign-store fixture.
    """
    adl = _load_adl()

    assert _store_violations(adl["components"], adl["stores"]) == []

    fixture = tmp_path / "delivery" / "adapters" / "wrong_store.py"
    fixture.parent.mkdir(parents=True)
    fixture.write_text(
        'import sqlite3\n\nconnection = sqlite3.connect("users.db")\n',
        encoding="utf-8",
    )
    delivery_components = dict(adl["components"])
    delivery_components["delivery"] = {
        **delivery_components["delivery"],
        "source_roots": [str(fixture.parent)],
    }
    foreign_violations = _store_violations(
        delivery_components, adl["stores"], relative_to=tmp_path
    )

    assert len(foreign_violations) == 1
    assert "users.db belongs to users, not delivery" in foreign_violations[0]

    shared_fixture = tmp_path / "shared" / "wrong_store.py"
    shared_fixture.parent.mkdir()
    shared_fixture.write_text(
        'import sqlite3\n\nconnection = sqlite3.connect("users.db")\n',
        encoding="utf-8",
    )
    shared_components = dict(adl["components"])
    shared_components["shared"] = {
        **shared_components["shared"],
        "source_roots": [str(shared_fixture.parent)],
    }
    shared_violations = _store_violations(
        shared_components, adl["stores"], relative_to=tmp_path
    )

    assert len(shared_violations) == 1
    assert "users.db belongs to users, not shared" in shared_violations[0]


def test_contract_http_entrypoints_match_routers_and_composition_root() -> None:
    """Match OpenAPI operations to mounted routers and the health route."""
    adl = _load_adl()
    app_tree = ast.parse(
        _repository_path(adl["composition_root"]["source"]).read_text(encoding="utf-8")
    )
    mounted_routers = {
        node.args[0].func.value.id
        for node in ast.walk(app_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "include_router"
        and node.args
        and isinstance(node.args[0], ast.Call)
        and isinstance(node.args[0].func, ast.Attribute)
        and node.args[0].func.attr in {"build_router", "build_route_router"}
        and isinstance(node.args[0].func.value, ast.Name)
    }
    assert mounted_routers == set(adl["composition_root"]["mounted_routers"])

    for contract_name, contract in adl["http_contracts"].items():
        contract_routes = {
            (_method, _normalize_path(path))
            for _method, path in _contract_routes(_repository_path(contract["path"]))
        }
        router_routes = {
            (_method, _normalize_path(path))
            for router_source in contract["routers"]
            for _method, path in _decorated_routes([_repository_path(router_source)])
        }
        assert router_routes == contract_routes, (
            f"{contract_name} router and OpenAPI operations differ: "
            f"router-only={sorted(router_routes - contract_routes)}, "
            f"contract-only={sorted(contract_routes - router_routes)}"
        )

    health = adl["composition_root"]["health"]
    health_routes = {
        (method.upper(), path)
        for node in ast.walk(app_tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        for decorator in node.decorator_list
        if isinstance(decorator, ast.Call)
        and isinstance(decorator.func, ast.Attribute)
        and isinstance(decorator.func.value, ast.Name)
        and decorator.func.value.id == "app"
        and decorator.func.attr.lower() in HTTP_METHODS
        and decorator.args
        and isinstance(decorator.args[0], ast.Constant)
        and isinstance(decorator.args[0].value, str)
        for method, path in [(decorator.func.attr, decorator.args[0].value)]
    }
    assert (health["method"], health["path"]) in health_routes
