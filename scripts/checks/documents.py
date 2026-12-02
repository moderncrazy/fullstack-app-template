import re
import os
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

LINK = re.compile(r"(?<!!)\[[^\]]+\]\(([^\s)]+)\)")
TASK_SECTIONS = {
    "spec.md": (
        ("问题", "Problem Statement"), ("实现决策", "Implementation Decisions"),
        ("测试决策", "Testing Decisions"), ("范围外", "Out of Scope"),
        ("验收标准", "Acceptance Criteria"),
    ),
    "verification.md": (("实际命令与结果", "验证结果", "Results"), ("未验证范围", "Limitations")),
}

# Immutable historical task documents predate these required headings.
LEGACY_TASKS = {"2026-11-27-standards", "2026-11-30-code-standards"}

MANAGED_DIRECTORIES = ("docs/standards", "docs/requirements", "docs/design", "docs/deployment",
                       "docs/templates", "development/tasks", "skills")
MANAGED_FILES = {"README.md", "AGENTS.md", "backend/README.md", "backend/AGENTS.md",
                 "frontend/README.md", "frontend/AGENTS.md"}


def managed_document(name):
    if name in MANAGED_FILES:
        return True
    return name.endswith(".md") and any(name.startswith(directory + "/") for directory in MANAGED_DIRECTORIES)


def managed_documents():
    names = set(MANAGED_FILES)
    for directory in MANAGED_DIRECTORIES:
        names.update(path.as_posix() for path in Path(directory).rglob("*.md"))
    return sorted(names)


def inspect(path: Path, check_links: bool = True) -> list[str]:
    content = path.read_text(encoding="utf-8")
    prose = re.sub(r"(?ms)^\s*```.*?^\s*```[^\n]*", "", content)
    errors = []
    if not re.search(r"(?m)^# \S", prose):
        errors.append("DOC001: missing document heading")
    if path.parts[0:2] == ("development", "tasks") and path.parent.name not in LEGACY_TASKS:
        for headings in TASK_SECTIONS.get(path.name, ()):
            if not any(re.search(rf"(?m)^## {heading}(?:\s|$|与|及)", prose) for heading in headings):
                errors.append(f"DOC002: missing section {headings[0]}")
    if not check_links:
        return errors
    for target in LINK.findall(prose):
        if re.match(r"^[a-zA-Z][\w+.-]*:", target) or target.startswith(("#", "//")):
            continue
        relative = unquote(target.split("#", 1)[0])
        if not (path.parent / relative).exists():
            errors.append(f"DOC003: missing link target {relative}")
    return errors


def changed_task_documents():
    if "WIKI_CHANGED_TASKS" in os.environ:
        return set(json.loads(os.environ["WIKI_CHANGED_TASKS"]))
    root = os.environ.get("WIKI_GIT_ROOT", str(Path.cwd()))
    base = os.environ.get("WIKI_BASE") or "HEAD"
    if set(base) == {"0"}:
        return None
    command = ["git", "-C", root, "diff", "--name-only", base, "--", "development/tasks"]
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        return None
    untracked = subprocess.run(["git", "-C", root, "ls-files", "--others", "--exclude-standard", "--", "development/tasks"],
                               text=True, capture_output=True)
    return set(result.stdout.splitlines() + untracked.stdout.splitlines())


def check_current_links(name, changed):
    if not name.startswith("development/tasks/"):
        return True
    if not name.endswith(("/spec.md", "/verification.md")):
        return True
    return changed is None or name in changed


def main() -> int:
    names = sys.argv[1:]
    if not names:
        names = managed_documents()
    changed = changed_task_documents()
    failed = False
    for name in sorted(set(names)):
        path = Path(name)
        if not managed_document(path.as_posix()) or not path.is_file():
            continue
        for error in inspect(path, check_current_links(name, changed)):
            print(f"{name}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
