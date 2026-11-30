"""Deterministic Python restrictions; run from the repository root."""
import ast
from pathlib import Path
import sys

if __package__:
    from .python_metrics import metric_diagnostics
    from .python_semantics import inspect_semantics
else:
    from python_metrics import metric_diagnostics
    from python_semantics import inspect_semantics

PROTOCOLS = {"typing.Protocol", "typing_extensions.Protocol"}
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
DYNAMIC_CALLS = {"eval", "exec", "builtins.eval", "builtins.exec"}


def qualified(node, aliases):
    if isinstance(node, ast.Name):
        return aliases.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return f"{qualified(node.value, aliases)}.{node.attr}"
    if isinstance(node, ast.Subscript):
        return qualified(node.value, aliases)
    return ""


def collect_aliases(tree):
    aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                if item.asname:
                    aliases[item.asname] = item.name
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for item in node.names:
                aliases[item.asname or item.name] = f"{node.module}.{item.name}"
    # Resolve simple aliases of known Protocol bases, including chained aliases.
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            value = qualified(node.value, aliases)
            if value not in PROTOCOLS:
                continue
            for target in node.targets:
                if isinstance(target, ast.Name) and aliases.get(target.id) not in PROTOCOLS:
                    aliases[target.id] = value
                    changed = True
    return aliases


def inspect_source(source, business=False, application=False):
    tree = ast.parse(source)
    aliases = collect_aliases(tree)
    errors = []
    protocol_classes = set()
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name not in protocol_classes:
                if any(qualified(base, aliases) in (PROTOCOLS | protocol_classes) for base in node.bases):
                    protocol_classes.add(node.name)
                    changed = True
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.ClassDef):
            if node.name in protocol_classes:
                errors.append((line, "PY001: Protocol inheritance is forbidden"))
            if business and len(node.bases) > 1:
                errors.append((line, "PY002: multiple inheritance in business modules is forbidden"))
        if isinstance(node, (ast.Lambda, ast.IfExp)):
            errors.append((line, "PY003: use named functions and explicit if"))
        if isinstance(node, COMPREHENSIONS):
            nested = any(isinstance(child, COMPREHENSIONS) for child in ast.walk(node) if child is not node)
            if len(node.generators) > 1 or nested:
                errors.append((line, "PY004: nested or multiple-for comprehension"))
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            errors.append((line, "PY005: bare except is forbidden"))
        if isinstance(node, ast.Call) and qualified(node.func, aliases) in DYNAMIC_CALLS:
            errors.append((line, "PY006: eval/exec is forbidden"))
    errors.extend(inspect_semantics(tree, aliases, qualified, business, application))
    return sorted(errors)


def source_files(root):
    for directory in ("backend/app", "backend/tests", "scripts", "tests"):
        for path in sorted((root / directory).rglob("*.py")):
            if "__pycache__" not in path.parts:
                yield path


def main():
    root = Path(__file__).resolve().parents[2]
    failed = False
    for path in source_files(root):
        relative = path.relative_to(root).as_posix()
        source = path.read_text(encoding="utf-8")
        lines = len(source.splitlines())
        if lines > 400:
            print(f"{relative}: PY007: {lines} lines exceeds 400", file=sys.stderr)
            failed = True
        elif lines > 250:
            print(f"warning: {relative}: PY007: {lines} lines exceeds 250")
        try:
            errors = inspect_source(source, business=relative.startswith("backend/app/features/"),
                                    application=relative.startswith("backend/app/"))
            for line, level, message in metric_diagnostics(source, ast.parse(source)):
                print(f"{level}: {relative}:{line}: {message}", file=sys.stderr)
                if level == "error":
                    failed = True
        except SyntaxError as exc:
            print(f"{relative}: {exc}", file=sys.stderr)
            failed = True
            continue
        for line, message in errors:
            print(f"{relative}:{line}: {message}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
