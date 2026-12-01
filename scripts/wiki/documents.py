"""Shared Wiki metadata, prose and Markdown references with source positions."""
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

WIKI_ROOT = "docs/requirements"
ROOT_PAGES = {"index.md", "overview.md", "glossary.md"}
SLUG = r"[a-z][a-z0-9]*(?:[-_][a-z0-9]+)*"
ID = re.compile(r"(?<![A-Za-z0-9_-])(?:MOD-[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*|(?:FEAT|FLOW|RULE)-[A-Z][A-Z0-9-]*-\d{3,}|DEC-\d{3,})(?![A-Za-z0-9_-])")
AC = re.compile(r"^AC-\d{3,}$")
LINK = re.compile(r'(?<!!)\[([^\]\n]+)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s{0,3}([\x60]{3,}|~{3,})")


@dataclass(frozen=True)
class Issue:
    rule: str
    path: str
    line: int
    message: str


@dataclass
class Document:
    path: str
    content: str
    metadata: dict = field(default_factory=dict)
    lines: list = field(default_factory=list)
    issues: list = field(default_factory=list)

    @property
    def identifier(self):
        return self.metadata.get("id", "")

    @property
    def status(self):
        return self.metadata.get("status", "")


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise ValueError("duplicate YAML key")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def yaml_mapping(text):
    value = yaml.load(text, Loader=UniqueLoader)
    if not isinstance(value, dict):
        raise ValueError("expected YAML mapping")
    return value


def markdown_lines(text, offset=0):
    fence = ""
    for number, line in enumerate(text.splitlines(), offset + 1):
        match = FENCE.match(line)
        if match:
            delimiter = match.group(1)
            if not fence:
                fence = delimiter
            elif delimiter[0] == fence[0] and len(delimiter) >= len(fence):
                if not line[match.end():].strip():
                    fence = ""
            continue
        if not fence:
            yield number, line


def front_matter(text):
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("missing YAML Front Matter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("unclosed YAML Front Matter") from exc
    return yaml_mapping("\n".join(lines[1:end])), "\n".join(lines[end + 1:]), end + 1


def parse_document(path, text):
    document = Document(path, text)
    relative = path.removeprefix(WIKI_ROOT + "/")
    if relative in ROOT_PAGES:
        document.lines = list(markdown_lines(text))
        return document
    try:
        metadata, body, offset = front_matter(text)
    except (ValueError, yaml.YAMLError, TypeError) as exc:
        document.issues.append(Issue("WIKI002", path, 1, str(exc)))
        document.lines = list(markdown_lines(text))
        return document
    document.metadata = metadata
    document.lines = list(markdown_lines(body, offset))
    for key in ("id", "type", "title", "status"):
        if not isinstance(metadata.get(key), str) or not metadata[key].strip():
            document.issues.append(Issue("WIKI002", path, 1, "missing/non-string " + key))
    return document


def headings(document):
    for number, line in document.lines:
        match = HEADING.match(line)
        if match:
            yield number, len(match.group(1)), match.group(2).strip()


def local_target(root, path, target):
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc:
        return None, ""
    raw = unquote(parsed.path)
    absolute = root / path
    if raw:
        absolute = absolute.parent / raw
    try:
        resolved = absolute.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return "", parsed.fragment
    return resolved, unquote(parsed.fragment)


def section_at(document, number):
    current = ""
    for position, level, title in headings(document):
        if position > number:
            break
        if level <= 2:
            current = ""
            if level == 2:
                current = title
    return current


def section_bodies(document):
    source = document.content.splitlines()
    markers = list(headings(document))
    result = {}
    for index, (number, level, title) in enumerate(markers):
        if level != 2:
            continue
        end = len(source)
        for following, next_level, _ in markers[index + 1:]:
            if next_level <= level:
                end = following - 1
                break
        body = "\n".join(source[number:end])
        body = re.sub(r"(?s)<!--.*?-->", "", body)
        result.setdefault(title, []).append(body.strip())
    return result
