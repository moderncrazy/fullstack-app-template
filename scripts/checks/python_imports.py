"""Resolve statically named local Python modules and symbols."""
import ast
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Module:
    name: str
    path: Path
    package: bool
    tree: ast.Module


@dataclass(frozen=True)
class Import:
    target: str
    local: str
    symbol: str
    line: int


def load_modules(root):
    modules = {}
    for path in sorted((root / "backend/app").rglob("*.py")):
        parts = list(path.relative_to(root / "backend").with_suffix("").parts)
        package = parts[-1] == "__init__"
        if package:
            parts.pop()
        name = ".".join(parts)
        modules[name] = Module(name, path, package, ast.parse(path.read_text(encoding="utf-8")))
    return modules


def resolve_prefix(module, node):
    if not node.level:
        return node.module or ""
    package = module.name.split(".")
    if not module.package:
        package.pop()
    if node.level > len(package):
        return ""
    prefix = package[:len(package) - node.level + 1]
    if node.module:
        prefix.extend(node.module.split("."))
    return ".".join(prefix)


def imports(module, modules):
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                local = item.asname or item.name.split(".")[0]
                yield Import(item.name, local, "", node.lineno)
        elif isinstance(node, ast.ImportFrom):
            prefix = resolve_prefix(module, node)
            for item in node.names:
                combined = prefix + "." + item.name
                if combined in modules:
                    yield Import(combined, item.asname or item.name, "", node.lineno)
                else:
                    yield Import(prefix, item.asname or item.name, item.name, node.lineno)


def qualified(node, aliases):
    if isinstance(node, ast.Name):
        return aliases.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return qualified(node.value, aliases) + "." + node.attr
    if isinstance(node, ast.Subscript):
        return qualified(node.value, aliases)
    return ""


def module_aliases(module, modules):
    aliases = {}
    for item in imports(module, modules):
        target = item.target
        if item.symbol:
            target += "." + item.symbol
        if not item.symbol and item.local == item.target.split(".")[0]:
            target = item.local
        aliases[item.local] = target
    for node in module.tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            aliases[node.name] = module.name + "." + node.name
    return aliases


def assignment_symbols(module, aliases):
    for node in module.tree.body:
        if not isinstance(node, ast.Assign):
            continue
        target = qualified(node.value, aliases)
        if not target:
            continue
        if isinstance(node.value, ast.Name) and node.value.id not in aliases:
            target = module.name + "." + target
        for variable in node.targets:
            if isinstance(variable, ast.Name):
                yield module.name + "." + variable.id, target


def local_symbols(module, modules):
    aliases = module_aliases(module, modules)
    definitions = {}
    for local, target in aliases.items():
        name = module.name + "." + local
        if name != target:
            definitions[name] = target
    definitions.update(assignment_symbols(module, aliases))
    return definitions


def dereference(name, symbols):
    seen = set()
    while name in symbols and name not in seen:
        seen.add(name)
        name = symbols[name]
    return name


def class_bases(node, module, aliases, symbols):
    result = []
    for base in node.bases:
        raw = qualified(base, aliases)
        if isinstance(base, ast.Name) and base.id not in aliases:
            if raw not in {"object", "Exception", "BaseException"}:
                raw = module.name + "." + raw
        result.append(dereference(raw, symbols))
    return result


def class_definitions(module, modules, symbols):
    aliases = module_aliases(module, modules)
    for node in ast.walk(module.tree):
        if isinstance(node, ast.ClassDef):
            name = module.name + "." + node.name
            yield name, (module, node.lineno, class_bases(node, module, aliases, symbols))


def class_graph(modules):
    symbols = {}
    classes = {}
    for module in modules.values():
        symbols.update(local_symbols(module, modules))
    for module in modules.values():
        classes.update(class_definitions(module, modules, symbols))
    return classes
