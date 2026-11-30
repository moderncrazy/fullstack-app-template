import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def python_violations(source: str) -> list[int]:
    tree = ast.parse(source)
    aliases = {"os"}
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "os":
                    aliases.add(alias.asname or alias.name)
        if isinstance(node, ast.ImportFrom) and node.module == "os":
            for alias in node.names:
                if alias.name in {"getenv", "environ", "environb", "getenvb", "putenv", "unsetenv"}:
                    imported.add(alias.asname or alias.name)
    lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "os":
            if any((alias.asname or alias.name) in imported for alias in node.names):
                lines.add(node.lineno)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            if node.value.id in aliases and node.attr in {"getenv", "environ", "environb", "getenvb", "putenv", "unsetenv"}:
                lines.add(node.lineno)
    return sorted(lines)


def check_python() -> int:
    failed = False
    for path in (ROOT / "backend/app").rglob("*.py"):
        if path.relative_to(ROOT).as_posix() == "backend/app/core/config.py":
            continue
        for line in python_violations(path.read_text()):
            print(f"{path.relative_to(ROOT)}:{line}: CFG003: use central settings", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(check_python())
