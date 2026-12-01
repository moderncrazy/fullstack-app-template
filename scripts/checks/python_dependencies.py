"""Python module boundaries, explicit public exports, cycles and inheritance."""
import ast
import re
import sys
from pathlib import Path

if __package__:
    from .python_imports import class_graph, imports, load_modules
else:
    from python_imports import class_graph, imports, load_modules

LAYERS = {"api", "schemas", "services", "repositories", "domain", "clients"}
ALLOW = {
    "api": {"api", "schemas", "services"},
    "schemas": {"schemas", "domain"},
    "services": {"services", "domain", "repositories", "clients"},
    "repositories": {"repositories", "domain"},
    "domain": {"domain"},
    "clients": {"clients", "domain", "schemas"},
}
PROTOCOLS = {"typing.Protocol", "typing_extensions.Protocol"}
IMPURE = {"fastapi", "starlette", "psycopg", "sqlalchemy", "requests", "httpx", "redis", "aiohttp", "urllib.request", "socket"}


def location(name):
    parts = name.split(".")
    if len(parts) >= 3 and parts[1] == "features":
        layer = "public"
        if len(parts) >= 4:
            layer = parts[3]
        return parts[2], layer
    if len(parts) >= 2:
        return "", parts[1]
    return "", ""


def explicit_exports(module, modules):
    exported = {}
    for item in imports(module, modules):
        feature, layer = location(item.target)
        if feature and layer == "services" and item.symbol:
            exported[item.local] = item.target + "." + item.symbol
    return exported


def check_public(module, modules):
    feature, layer = location(module.name)
    if not feature or layer != "public":
        return
    if not module.package:
        yield 1, "ARCH001: feature entry must be a package __init__.py"
    for statement in module.tree.body:
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str):
            continue
        if isinstance(statement, ast.Assign):
            if all(isinstance(target, ast.Name) and target.id == "__all__" for target in statement.targets):
                continue
        yield statement.lineno, "ARCH002: public feature entry may only export contracts"


def check_structure(module):
    feature, layer = location(module.name)
    for part in module.name.split("."):
        if not re.fullmatch(r"[a-z][a-z0-9_]*", part):
            yield 1, "ARCH001: Python module path must be snake_case"
    if feature and layer not in LAYERS | {"public"}:
        yield 1, "ARCH001: feature source must be in a responsibility directory"
    if module.name != "app" and module.name.split(".")[1:2] not in [["main"], ["serve"], ["core"], ["features"], ["infrastructure"], ["shared"]]:
        yield 1, "ARCH001: application source outside approved root structure"
    if module.path.name in {"common.py", "helper.py", "utils.py"}:
        yield 1, "ARCH001: use a responsibility-specific file name"


def external_error(source, target):
    feature, layer = location(source)
    if feature and layer in {"services", "repositories"} and target.startswith(("fastapi", "starlette")):
        return "ARCH004: services/repositories must not depend on HTTP framework"
    if feature and layer == "api" and target.split(".")[0] in {"psycopg", "sqlalchemy", "redis"}:
        return "ARCH004: API must not directly depend on a persistence driver"
    if feature and layer in {"domain", "schemas"}:
        if any(target == item or target.startswith(item + ".") for item in IMPURE):
            return "ARCH004: domain/schema must not depend on I/O or HTTP framework"
    return ""


def cross_feature_error(source, item, modules):
    _, layer = location(source)
    _, target_layer = location(item.target)
    if layer != "services" or target_layer != "public":
        return "ARCH003: cross-module calls must use the target public service from a service"
    target = modules.get(item.target)
    if target is None or not item.symbol or item.symbol not in explicit_exports(target, modules):
        return "ARCH003: cross-module import must name an exported service contract"
    return ""


def technical_error(source_layer, target_feature, target_layer):
    if source_layer not in {"shared", "infrastructure"}:
        return ""
    if target_feature or target_layer in {"core", "main", "serve"}:
        return "ARCH004: technical/shared layers must not depend on assembly or business modules"
    if source_layer == "shared" and target_layer == "infrastructure":
        return "ARCH004: shared must not depend on infrastructure"
    return ""


def allowed_pure_contract(layer, target):
    if target in {"app.infrastructure.errors.definitions", "app.infrastructure.errors.exceptions"}:
        return True
    return layer == "schemas" and target.startswith("app.infrastructure.schemas.")


def business_to_technical_error(source_layer, target_layer, target):
    if target_layer in {"main", "serve", "core"}:
        return "ARCH004: business module must not depend on assembly"
    if source_layer in {"domain", "schemas"} and target_layer == "infrastructure":
        if not allowed_pure_contract(source_layer, target):
            return "ARCH004: domain/schema must not depend on infrastructure implementation"
    if source_layer == "api" and target_layer == "infrastructure":
        if not target.startswith(("app.infrastructure.responses", "app.infrastructure.http", "app.infrastructure.exceptions", "app.infrastructure.config", "app.infrastructure.schemas", "app.infrastructure.errors.definitions", "app.infrastructure.errors.exceptions")):
            return "ARCH004: API must not access database or technical implementation directly"
    return ""


def local_error(source, item, modules):
    source_feature, source_layer = location(source)
    target_feature, target_layer = location(item.target)
    if source_layer in {"main", "serve", "core"}:
        return ""
    if not source_feature:
        return technical_error(source_layer, target_feature, target_layer)
    if not target_feature:
        return business_to_technical_error(source_layer, target_layer, item.target)
    if source_feature != target_feature:
        return cross_feature_error(source, item, modules)
    if source_layer in ALLOW and target_layer not in ALLOW[source_layer]:
        return "ARCH004: forbidden intra-module layer dependency"
    return ""


def graph_errors(modules):
    edges = {}
    errors = []
    for name, module in modules.items():
        edges[name] = set()
        for line, message in (*check_structure(module), *check_public(module, modules)):
            errors.append((module.path, line, message))
        for item in imports(module, modules):
            if item.target.startswith("app."):
                if item.target in modules and item.target != name:
                    edges[name].add(item.target)
                message = local_error(name, item, modules)
            else:
                message = external_error(name, item.target)
                _, layer = location(name)
                if layer in {"domain", "services"} and item.symbol == "HTTPException" and item.target.startswith(("fastapi", "starlette")):
                    message = "ARCH004: Domain/Service cannot use HTTPException"
            if message:
                errors.append((module.path, item.line, message))
    for cycle in cycles(edges):
        errors.append((modules[cycle[0]].path, 1, "ARCH005: circular import " + " -> ".join(cycle)))
    return errors


def cycles(edges):
    active = []
    visited = set()
    found = []

    def visit(node):
        if node in active:
            found.append(active[active.index(node):] + [node])
            return
        if node in visited:
            return
        active.append(node)
        for target in sorted(edges.get(node, ())):
            visit(target)
        active.pop()
        visited.add(node)

    for node in sorted(edges):
        visit(node)
    return found


def ancestors(name, graph, seen):
    if name in seen:
        return set()
    seen.add(name)
    result = set()
    if name in graph:
        for base in graph[name][2]:
            result.add(base)
            result.update(ancestors(base, graph, seen))
    return result


def inheritance_errors(modules):
    graph = class_graph(modules)
    for name, (module, line, bases) in graph.items():
        parents = ancestors(name, graph, set())
        if parents & PROTOCOLS:
            yield module.path, line, "PY001: direct or indirect Protocol inheritance is forbidden"
        feature, _ = location(module.name)
        if not feature:
            continue
        business_parents = [parent for parent in parents if parent.startswith("app.features.") and parent in graph]
        if len(business_parents) > 1 and not parents & {"Exception", "BaseException", "builtins.Exception", "builtins.BaseException"}:
            yield module.path, line, "PY012: deep business inheritance is forbidden"


def inspect_repository(root):
    modules = load_modules(root)
    return graph_errors(modules) + list(inheritance_errors(modules))


def main():
    root = Path(__file__).resolve().parents[2]
    errors = inspect_repository(root)
    for path, line, message in errors:
        print(f"{path.relative_to(root)}:{line}: {message}", file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
