import re
import sys
from pathlib import Path
from urllib.parse import unquote

LINK = re.compile(r"(?<!!)\[[^\]]+\]\(([^\s)]+)\)")
TASK_SECTIONS = {
    "spec.md": (
        ("问题", "Problem Statement"), ("实现决策", "Implementation Decisions"),
        ("测试决策", "Testing Decisions"), ("范围外", "Out of Scope"),
    ),
    "verification.md": (),
}


def inspect(path: Path) -> list[str]:
    content = path.read_text(encoding="utf-8")
    prose = re.sub(r"(?ms)^\s*```.*?^\s*```[^\n]*", "", content)
    errors = []
    if not re.search(r"(?m)^# \S", prose):
        errors.append("DOC001: missing document heading")
    if path.parts[0:2] == ("development", "tasks"):
        for headings in TASK_SECTIONS.get(path.name, ()):
            if not any(re.search(rf"(?m)^## {heading}", prose) for heading in headings):
                errors.append(f"DOC002: missing section {headings[0]}")
    for target in LINK.findall(prose):
        if re.match(r"^[a-zA-Z][\w+.-]*:", target) or target.startswith(("#", "//")):
            continue
        relative = unquote(target.split("#", 1)[0])
        if not (path.parent / relative).exists():
            errors.append(f"DOC003: missing link target {relative}")
    return errors


def main() -> int:
    names = sys.argv[1:]
    if not names:
        names = []
        for directory in ("docs", "development", "frontend", "backend"):
            for path in Path(directory).glob("*.md"):
                names.append(str(path))
        for directory in ("docs", "development"):
            names.extend(str(path) for path in Path(directory).glob("**/*.md") if path.parent != Path(directory))
        names.extend(["README.md", "AGENTS.md"])
    failed = False
    for name in sorted(set(names)):
        path = Path(name)
        if not path.exists():
            continue
        for error in inspect(path):
            print(f"{name}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
