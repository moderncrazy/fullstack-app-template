"""Read-only Wiki model shared by validation and retrieval."""
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT_PAGES = {"index.md", "overview.md", "glossary.md"}
KINDS = {"features": "feature", "flows": "flow", "rules": "rule", "decisions": "decision"}
ID_TEXT = r"(?:MOD-[A-Z0-9]+(?:-[A-Z0-9]+)*|(?:FEAT|FLOW|RULE)-[A-Z0-9]+(?:-[A-Z0-9]+)*-[0-9]{3,}|DEC-[0-9]{3,})"
ID_PATTERN = re.compile(ID_TEXT)
ID_REFERENCE = re.compile(r"(?<![A-Za-z0-9_-])(" + ID_TEXT + r")(?:#(AC-[0-9]{3,}))?(?![A-Za-z0-9_-])")
AC_HEADING = re.compile(r"^AC-([0-9]{3,})(?:\s|$|[：:])")


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        keys = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in keys:
                raise ValueError("duplicate front matter key")
            keys.add(key)
        return super().construct_mapping(node, deep=deep)


@dataclass(frozen=True)
class Page:
    path: Path
    kind: str
    module: str | None
    id: str
    title: str
    status: str
    body: str


@dataclass(frozen=True)
class Problem:
    path: Path
    rule: str
    message: str

    def __str__(self):
        return f"{self.path}: {self.rule}: {self.message}"


def page_location(path):
    parts = path.parts
    if len(parts) == 1 and parts[0] in ROOT_PAGES:
        return "root", None
    if len(parts) == 2 and parts[0] in {"flows", "rules", "decisions"}:
        return KINDS[parts[0]], None
    if len(parts) == 3 and parts[0] == "modules" and parts[2] == "index.md":
        return "module", parts[1]
    if len(parts) == 4 and parts[0] == "modules" and parts[2] in {"features", "flows", "rules"}:
        return KINDS[parts[2]], parts[1]
    raise ValueError("invalid Wiki page location")


def read_front_matter(text):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing YAML front matter")
    for index, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            data = yaml.load("".join(lines[1:index]), Loader=UniqueLoader)
            if not isinstance(data, dict):
                raise ValueError("front matter must be a mapping")
            return data, "".join(lines[index + 1:])
    raise ValueError("unclosed YAML front matter")


def required_metadata(data):
    for key in ("id", "type", "title", "status"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError("missing or invalid metadata field: " + key)


def validate_metadata(data, kind, module):
    required_metadata(data)
    if data["type"] != kind:
        raise ValueError("type must match the page directory")
    if data["status"] not in {"draft", "active", "deprecated"}:
        raise ValueError("invalid page status")
    if module is None:
        if "module" in data:
            raise ValueError("global page must omit module")
    elif data.get("module") != module:
        raise ValueError("module must match the containing directory")
    prefix = {"module": "MOD", "feature": "FEAT", "flow": "FLOW", "rule": "RULE", "decision": "DEC"}[kind]
    identifier = data["id"]
    if not ID_PATTERN.fullmatch(identifier) or not identifier.startswith(prefix + "-"):
        raise ValueError("invalid knowledge ID for page type")


def parse_page(path, text):
    kind, module = page_location(path)
    if kind == "root":
        return Page(path, kind, None, "", path.stem, "active", text)
    try:
        data, body = read_front_matter(text)
        required_metadata(data)
    except (ValueError, TypeError, yaml.YAMLError) as exc:
        raise ValueError("WIKI002: invalid front matter: " + str(exc)) from None
    try:
        validate_metadata(data, kind, module)
    except ValueError as exc:
        raise ValueError("WIKI003: " + str(exc)) from None
    return Page(path, kind, module, data["id"], data["title"], data["status"], body)


def read_page(path, root):
    relative = path.relative_to(root)
    try:
        page_location(relative)
    except ValueError as exc:
        return Problem(relative, "WIKI001", str(exc))
    try:
        return parse_page(relative, path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        return Problem(relative, "WIKI002", str(exc))
    except ValueError as exc:
        rule, _, message = str(exc).partition(": ")
        return Problem(relative, rule, message)


def load_pages(root):
    pages = {}
    problems = []
    for name in sorted(ROOT_PAGES):
        if not (root / name).is_file():
            problems.append(Problem(Path(name), "WIKI001", "missing required root page"))
    for path in sorted(root.rglob("*.md")):
        result = read_page(path, root)
        if isinstance(result, Problem):
            problems.append(result)
            continue
        pages[result.path] = result
    return pages, problems


def index_ids(pages):
    result = {}
    problems = []
    for page in pages.values():
        if not page.id:
            continue
        if page.id in result:
            problems.append(Problem(page.path, "WIKI004", "duplicate ID " + page.id))
            continue
        result[page.id] = page
    return result, problems


def summary(page):
    return {
        "id": page.id, "type": page.kind, "module": page.module,
        "title": page.title, "status": page.status,
        "path": (Path("docs/requirements") / page.path).as_posix(),
    }
