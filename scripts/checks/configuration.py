import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


ENV_NAMES = {"getenv", "environ", "environb", "getenvb", "putenv", "unsetenv"}


def os_aliases(tree):
    aliases = {"os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "os":
                    aliases.add(alias.asname or alias.name)
    return aliases


def env_import(node):
    return isinstance(node, ast.ImportFrom) and node.module == "os" and any(
        alias.name in ENV_NAMES for alias in node.names
    )


def env_attribute(node, aliases):
    return (
        isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
        and node.value.id in aliases and node.attr in ENV_NAMES
    )


def python_violations(source: str) -> list[int]:
    tree = ast.parse(source)
    aliases = os_aliases(tree)
    lines = set()
    for node in ast.walk(tree):
        if env_import(node) or env_attribute(node, aliases):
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
